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
    podman-compose -f /opt/halogen/docker-compose.yml --env-file /opt/halogen/.env up -d dashboard

Only the dashboard is recreated; the engine keeps running. Old image tag:
`localhost/halogen-dashboard:backup-20261207`.

## Verification

- `/api/series` returns the six `*_max` columns with values; `/api/snapshot.last_valid` fills after
  one request.
- Headless screenshots (`xvfb-run -a chromium-browser --headless=new --no-sandbox … --screenshot`)
  show `78.5 tokens/s / 最后有效 · 3 分钟前` when idle and `134 tokens/s / 峰值 · 18:45:18` in the
  1 h range; a vision check found no clipping/overlap.
