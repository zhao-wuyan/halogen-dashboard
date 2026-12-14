# Local patches (2026-12-07)

This tree is **not** a git checkout; upstream updates replace files. Local changes vs upstream are in
`local-changes-20261207.diff`.

## What changed

1. **Rate tiles keep their last value.** While the engine is idle it reports 0 for every rate, which
   made the dashboard show 0 everywhere. The cards now fall back to the collector's `last_valid`
   reading and label it `最后有效 · N 前`. The store now consumes the `last_valid` SSE event and the
   `last_valid` field of the snapshot.
2. **Sparklines follow the selected range.** `Spark` used to always draw the last 5 minutes of the
   live buffer, even in history mode. It now draws `live`/`hist` over `xFrom…xTo`.
3. **History tiles show the range peak.** New rollup columns
   `gen_speed_max, throughput_max, prefill_speed_max, prefill_throughput_max, requests_per_min_max,
   mean_service_time_max` (storage.rs `series()`), surfaced by `SERIES_FIELDS`, `buffer.append`, and
   `Dashboard.peak()`. Tiles print `峰值 · time` under the value. `Tile` now renders the note even
   when a sparkline is present.

## Rebuild / deploy

    export http_proxy=http://127.0.0.1:7897 https_proxy=$http_proxy
    podman build --network host -t localhost/halogen-dashboard:latest /opt/halogen-dashboard
    podman rm -f halogen-dashboard
    podman-compose -f /opt/halogen/docker-compose.yml --env-file /opt/halogen/.env up -d --no-deps dashboard

`--no-deps` matters: without it podman-compose also recreates the `halogen` engine container
(happened on 2026-12-09, dropping /metrics for ~11 minutes), which is not what you want when only
the dashboard image changed.

Only the dashboard is recreated; the engine keeps running. Old image tag:
`localhost/halogen-dashboard:backup-20261207`.

## Verification

- `/api/series` returns the six `*_max` columns with values; `/api/snapshot.last_valid` fills after
  one request.
- Headless screenshots (`xvfb-run -a chromium-browser --headless=new --no-sandbox … --screenshot`)
  show `78.5 tokens/s / 最后有效 · 3 分钟前` when idle and `134 tokens/s / 峰值 · 18:45:18` in the
  1 h range; a vision check found no clipping/overlap.

## 2026-12-09: merged upstream 2197773 → 8bb36b1

The repo is now a git clone of `github.com/Quat3rnion/halogen-dashboard` with `upstream` = original and
`origin` = fork `zhao-wuyan/halogen-dashboard`; branch `local-patches` holds the local work and local
`main` tracks `upstream/main` (never checked out, so the working tree stays on the patched version).

Upstream brought: Prometheus gauge-family fix (`36b7285`), Slots grid (`0cf6e76`), KV split into
live requests / prompt cache (`603dd19`, new `kv_live_use` + `kv_cache_use` derived in `TimeBuffer.splitKv`),
throughput estimated over request run time (`8bb36b1`, `estimated` legend + `amend` SSE event).

Conflicts (3 files) were resolved by keeping the local zh-CN labels, `lastValid` fallback, `maxOf`
range peaks and range-aware sparks, while adopting the upstream Slots grid (`BAR_MAX`/`gridCols`),
the extra KV lines, the `estimated` flag and the `amend` SSE handler next to local `last_valid`.
`i18n-zh-patch.py` got a new `Chart.svelte` section plus `Slots of … positions` and `Totals, …`,
because upstream added English strings (`Latest`, `estimated` + tooltip, empty-state texts, `max`).

### podman-compose proxy trap (fixed in /opt/halogen/docker-compose.yml)

podman-compose injects the host's `http_proxy/https_proxy` into the container, and the `dashboard`
service had no `NO_PROXY`, so `HALOGEN_URL=http://halogen:8731` was routed to a proxy that does not
exist inside the container → `/metrics` unreachable, panel stuck on `中断` (outage) even though the
engine was healthy. Fix: the service now sets
`NO_PROXY: "halogen,engine,api,127.0.0.1,localhost"` (and `no_proxy`). Backup of the previous compose
file: `/opt/halogen/docker-compose.yml.bak-pre-no-proxy-20261209`.

## 2026-12-09: host hardware panel (`/api/host`)

Adds a hardware section at the bottom of the page: static machine configuration plus live CPU,
RAM, GPU, shared VRAM (GTT) and NPU readings with 5 minute sparklines. It is collected by the
dashboard itself, not by Halogen, so it keeps working while the engine is down.

- `crates/collector/src/host.rs`: `HostConfig` / `HostNow` / `HostPoint` / `Host` and a
  `HostSampler` refreshed every 2 s, keeping the last 150 points (`SERIES_LEN`) in memory only.
  CPU and memory totals come from `sysinfo`; everything else is read from `/sys` and `/proc`,
  which the container already sees read-only without extra mounts.
- `/api/host` returns the whole `Host`; the `host` event on `/api/stream` pushes the same value
  every 2 s, and the frontend also calls `fetchHost()` once on start so the first render is filled.
- RAM is reported twice: `mem_used_phys = MemTotal - MemFree` is the headline (the qwen4 weights
  and the n-gram table live in the page cache of this UMA box, so `MemTotal - MemAvailable`
  hides them), while `mem_app = MemTotal - MemAvailable` and `mem_cache = used_phys - app`
  show what `free` calls used and what the cache holds. On 2026-12-09: 71 GiB / 124.9 GiB phys,
  29.6 GiB app, 41.5 GiB cache.
- GPU: `gpu_busy_percent`, `power1_average` (PPT, 11-15 W idle → 73 W while generating),
  amdgpu edge temperature and the `*` line of `pp_dpm_sclk`. Shared memory is the GTT
  (`mem_info_gtt_used/_total`, 124 GiB), the 512 MiB carveout is only the fixed window.
- NPU: `amdxdna` exposes no utilisation counter, only `runtime_status` and the cumulative
  `runtime_active_time` / `runtime_suspended_time`; the panel shows the powered-on share of
  the last interval and says so in the caption.
- Container limits: `/sys` and `/proc` of the host are readable, but the engine's own
  `/proc/<pid>` is not (`Permission denied` without `--userns=host`), so the panel never reports
  the engine's RSS/smaps.
- `sysinfo 0.40` API notes: `System::new_with_specifics()` returns `Result`, `load_average()` returns
  `Result<LoadAvg>`, `physical_core_count()` is an associated function, and the builder is
  `CpuRefreshKind::with_usage()` (not `with_cpu_usage`). There is no `hwmon` crate on crates.io,
  so temperatures and power come from a small hand-rolled `/sys/class/hwmon` scan by chip `name`.
- Frontend: `web/src/components/Hardware.svelte` (specs table + 5 tiles) and
  `web/src/components/HostSpark.svelte` (26 px SVG line, 0..1 normalised), mounted in
  `web/src/App.svelte` after the arrangeable blocks (so it is outside the layout editor).
  Their strings are written in Chinese directly: they are new local files, not upstream ones,
  so `i18n-zh-patch.py` has no entries for them (`--check` stays 命中=0 未命中=0).
- Verified: `cargo check --bins --all-targets` clean, `npm run check` 0 errors/0 warnings,
  `npm run build` ok, image rebuilt and container restarted with
  `podman-compose -f /opt/halogen/docker-compose.yml --env-file /opt/halogen/.env up -d --no-deps dashboard`
  (image backup tag `localhost/halogen-dashboard:backup-20261209-before-hw`). `/api/host` returns
  `kernel: 7.3.8-200.fc44.x86_64`, `gpu_model: AMD Radeon (1002:1586)`,
  `npu_fw: 1.1.2.65`, GTT 21.6 GiB / 124 GiB; headless screenshot OCR shows the section rendering.

## 2026-12-09: hardware popover in the header + draggable hardware cards

Rebuilds the hardware section from a page-wide panel into something you open only when needed.

- The five live tiles and the spec list moved into a popover that opens from an icon button in
  the header, placed immediately before the `实时` status (`web/src/components/Header.svelte` mounts
  `<Hardware />` inside `.controls`). The panel is `position: fixed`, pinned to the header's bottom
  (measured at open time) and to the page's right gutter, so it never gets clipped off-screen;
  it closes on outside pointerdown, on `Escape`, and on the × button. The button is icon-only
  (34 px, chip glyph, `title` carries the label) because a labelled button pushed `.bar` into a
  second row at 1545 px width — the wrap cost there is ~76 px and a text+icon button is 64 px.
- Each tile is now a block-definition candidate: `web/src/lib/hardware.ts` holds
  `HwCardId` (`cpu|mem|gpu|gtt|npu`), `HW_CARDS` (`{id,title,blockId,width:4}` → `hw-cpu`…`hw-npu`),
  the drag MIME `application/x-halogen-hw`, `hwView()` (title/value/of/detail) and `hwSpark()`.
  `web/src/components/HardwareCard.svelte` renders one card in two densities: `pop` (small,
  `--raised` background, 24 px spark) and `grid` (block-sized, `--surface`, 2 rem headline,
  34 px spark). Strings stay Chinese, like the rest of the local files.
- Layout: `web/src/lib/layout.svelte.ts` grew optional blocks — `BlockDef.optional`,
  `Block.placed`, `Saved.placed`, `isOptional()`, `place(id, before?)`, `unplace(id)`, and
  `placedIds` used by `moveTo`/`step` so an unplaced card never appears in `order` semantics.
  Cards are added from the popover (the `＋`/`✓` badge in the tile corner) or by dragging the tile
  out: `Hardware.svelte` sets `text/plain` + the hardware MIME in `dragstart`, `Block.svelte`
  accepts it in `ondragover`/`ondrop` and calls `place(id, block.id)`, and the blocks `section` in
  `App.svelte` accepts a drop anywhere to append at the end. `App.svelte` registers the five
  cards as `optional` blocks (width 4) and renders `layout.blocks.filter(b => b.placed)`.
  Once placed they are ordinary blocks: the `布局` editor's drag handle, arrows, `1/4 1/3 1/2 全`,
  `Hide` and `恢复默认` all work on them.
- Two Svelte 5 gotchas worth remembering here: `style:height="`${h}px`"` is silently dropped —
  write `style:height={h + 'px'}` (this had left every spark 110 px tall and every card stretched),
  and `querySelector('.panel')` in a smoke test matches `Panels.svelte`, not the popover
  (use `[role=dialog][aria-label=主机硬件]`).
- Verified: `npm run check` 0 errors/0 warnings, `npm run build` ok, and in headless Chromium
  (dev server + real collector at 127.0.0.1:8790) the popover opens under the header at
  641..1521 px, holds five 133 px cards on one row (light and dark), a card copied with `＋`
  shows up as an editable block, and a synthetic `drop` carrying the MIME reorders
  `halogen-layout` from `localStorage` (`placed: ["hw-mem","hw-gpu"]`, `hw-gpu` inserted before
  the block it was dropped on).

### 2026-12-09 (later): header wrap fix, two card designs

- The header broke onto a second row and stranded the icon button above `实时` because
  `.controls` itself had `flex-wrap: wrap`: the group split internally, so the new button stayed
  on the previous line while the rest wrapped. `.controls` is now `flex-wrap: nowrap; flex: none`,
  so it is atomic; it either sits next to the meta or moves down as a whole.
- Freed the width the extra button needed at 1560 px: `.bar` column gap `--sp-5` → `--sp-4`,
  `.meta` gap `--sp-5` → `--sp-4`, `.conn` `min-width: 7.5rem` → `5rem` (still fits `重连中`),
  `.seg label` padding `0 9px` → `0 7px`, `.controls` gap `--sp-3` → `--sp-2`. Header is 55 px
  (one row) at 1560; at 1440 and below it wraps to id+meta / controls, which is the intended
  narrow behaviour. Do not give `.meta` `flex-basis: 0` — that makes it wrap internally into three
  rows at 1280 instead of letting the controls move down.
- The two card forms are now visibly different instead of one template at two sizes:
  `HardwareCard.svelte` renders `.pop` (popover: label, reading, a 3 px share bar for 内存/显存,
  up to three lines of detail, **no chart**) and `.grid` (placed block: 2 rem reading, detail,
  a 64 px area chart, `近 5 分钟` caption and `5 分钟前 / 现在` axis). `HwView.ratio` (0..1) was
  added for the share bar only.
- `HostSpark.svelte` gained `area` and `dot`: the line is closed to the baseline and filled at
  `fill-opacity: 0.16`, and the current value is drawn as a CSS dot positioned by percentage
  (an `<circle>` would be stretched by `preserveAspectRatio="none"`). Tone now comes from a
  `--tone` custom property set by a class on the wrapper.

### 2026-12-09 (fix): RAM numbers must add up

`应用 + 缓存 + 可用` was internally inconsistent: `mem_available` (MemAvailable) already counts the
reclaimable page cache, so the three terms summed to ~174 GiB on a 125 GiB box (80.6 used + 93.4
available). The card now shows `应用 · 缓存 · 空闲` where `空闲 = mem_total - mem_used_phys`
(= MemFree), so 应用 + 缓存 = 已用（物理口径）and the three terms always total the box.
`HwView.hint` carries the MemAvailable caveat as a tooltip instead of a competing number: the
cache holds the weights and the N-gram table, Linux calls it reclaimable, and reclaiming it is
exactly what makes the engine crawl — so do not size a new model against MemAvailable.
Do not put `mem_available` back on the detail line.

### 2026-12-09 (fix): the empty band under the tile rows

Every tile carried a 26 px empty strip: the "last valid / peak" note was made always-rendered with
a hard `height: 26px` so tiles would not resize when a note appears. In the live view the note is
always empty, so the whole row showed a fixed blank band (125 px tiles, ~95 px of content).
The note now lives on the label line (`.label` already is a `space-between` row), the label keeps
its width (`flex: 0 0 auto`) and the note ellipsizes instead (`flex: 0 1 auto; min-width: 0`), so
tiles are 97 px and still never change height. Note text is shortened for that narrow space:
`峰值 · 12月8日` on wide ranges, `峰值 · 11:56` otherwise (`dayLabel` / `hm` in lib/format.ts).
Do not re-add a dedicated note row — reserve space on a line that already exists.
