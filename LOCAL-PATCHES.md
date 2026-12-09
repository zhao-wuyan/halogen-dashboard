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
