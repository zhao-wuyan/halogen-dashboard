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
