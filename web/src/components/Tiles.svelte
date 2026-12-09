<script lang="ts">
  import { ago, absTime, clockTime, compact, pctValue, rate, secondsParts, DASH, int } from '../lib/format';
  import { kvTone, slotTone } from '../lib/status';
  import { dash } from '../lib/store.svelte';
  import type { SeriesField } from '../lib/types';
  import Tile from './Tile.svelte';

  const s = $derived(dash.latest);
  const slots = $derived(dash.info?.slots ?? null);
  const live = $derived(dash.isLive);
  const sTone = $derived(slotTone(s, slots));
  const kTone = $derived(kvTone(s?.kv_use));
  const busy = $derived(s?.busy_slots ?? null);
  // Up to 8 Slots show as bars. More Slots collapse to a grid of small squares
  // that keeps the tile height: 8 columns up to 32 Slots, then 16, then 32.
  const BAR_MAX = 8;
  const gridCols = $derived(slots === null || slots <= 32 ? 8 : slots <= 64 ? 16 : 32);
  const tot = $derived(dash.rangeTotals);

  /** Tile value: the live reading, or the peak of the selected range. */
  function v(field: SeriesField, x: number | null | undefined): number | null {
    if (dash.isLive) return x ?? null;
    return dash.peak(field)?.value ?? null;
  }

  /** Rate tiles keep the last non-zero reading while the engine is idle. */
  function shown(field: SeriesField, x: number | null | undefined): number | null {
    if (x !== null && x !== undefined && x > 0) return x;
    if (!dash.isLive) return v(field, x);
    return dash.lastValid[field]?.value ?? x ?? null;
  }

  /** Note under a tile: the age of a stale reading, or when the range peak was taken. */
  function note(field: SeriesField, x: number | null | undefined): string {
    if (dash.isLive) {
      if (x !== null && x !== undefined && x > 0) return '';
      const lv = dash.lastValid[field];
      return lv ? `最后有效 · ${ago(lv.t, dash.now)}` : '';
    }
    const p = dash.peak(field);
    if (!p) return '';
    const wide = dash.xTo - dash.xFrom > 86_400_000;
    return `峰值 · ${wide ? absTime(p.t) : clockTime(p.t)}`;
  }

  const busyVal = $derived(v('busy_slots', busy));
  const oldest = $derived(secondsParts(v('busy_for', s?.busy_for)));
  const svc = $derived(secondsParts(v('mean_service_time', s?.mean_service_time)));
</script>

<section class="tiles" aria-label="实时值">
  <Tile label="生成速度" value={rate(shown('gen_speed', s?.gen_speed))} unit="tokens/s" field="gen_speed" note={note('gen_speed', s?.gen_speed)} />
  <Tile label="吞吐" value={rate(shown('throughput', s?.throughput))} unit="tokens/s" field="throughput" note={note('throughput', s?.throughput)} />
  <Tile label="预填充速度" value={rate(shown('prefill_speed', s?.prefill_speed))} unit="tokens/s" field="prefill_speed" note={note('prefill_speed', s?.prefill_speed)} />
  <Tile label="预填充吞吐" value={rate(shown('prefill_throughput', s?.prefill_throughput))} unit="tokens/s" field="prefill_throughput" note={note('prefill_throughput', s?.prefill_throughput)} />
  <Tile
    label="忙碌槽位"
    value={busyVal === null ? DASH : int(busyVal)}
    unit={slots ? `/ ${slots}` : ''}
    field="busy_slots"
    sparkMax={slots}
    tone={live ? sTone : 'none'}
    note={note('busy_slots', busy)}
  >
    {#snippet extra()}
      {#if slots && live}
        <span
          class="slots"
          class:grid={slots > BAR_MAX}
          class:dense={slots > 64}
          style:--cols={gridCols}
          aria-hidden="true"
        >
          {#each { length: slots } as _, i (i)}
            <span class="slot" class:on={busy !== null && i < busy}></span>
          {/each}
        </span>
      {/if}
    {/snippet}
  </Tile>
  <Tile label="排队请求" value={int(v('queued', s?.queued))} field="queued" tone={live ? sTone : 'none'} note={note('queued', s?.queued)} />
  <Tile label="最老请求时长" value={oldest[0]} unit={oldest[1]} field="busy_for" note={note('busy_for', s?.busy_for)} />
  <Tile label="KV 池使用率" value={pctValue(v('kv_use', s?.kv_use))} unit="%" field="kv_use" sparkMax={1} tone={live ? kTone : 'none'} note={note('kv_use', s?.kv_use)} />
  <Tile label="提示缓存命中率" value={pctValue(v('prompt_cache_hit_rate', s?.prompt_cache_hit_rate))} unit="%" field="prompt_cache_hit_rate" sparkMax={1} note={note('prompt_cache_hit_rate', s?.prompt_cache_hit_rate)} />
  <Tile label="草稿接受率" value={pctValue(v('draft_acceptance', s?.draft_acceptance))} unit="%" field="draft_acceptance" sparkMax={1} note={note('draft_acceptance', s?.draft_acceptance)} />
  <Tile label="请求/分钟" value={rate(shown('requests_per_min', s?.requests_per_min))} field="requests_per_min" note={note('requests_per_min', s?.requests_per_min)} />
  <Tile label="平均服务时长" value={svc[0]} unit={svc[1]} field="mean_service_time" note={note('mean_service_time', s?.mean_service_time)} />

  <div class="totals">
    <p class="tlabel">Totals, {dash.rangeDef.name.toLowerCase()}</p>
    <dl>
      <div>
        <dt>请求数</dt>
        <dd class="num" title={tot ? int(tot.requests) : undefined}>{compact(tot?.requests)}</dd>
      </div>
      <div>
        <dt>生成 Token 数</dt>
        <dd class="num" title={tot ? int(tot.predicted_tokens) : undefined}>{compact(tot?.predicted_tokens)}</dd>
      </div>
      <div>
        <dt>提示 Token 数</dt>
        <dd class="num" title={tot ? int(tot.prompt_tokens) : undefined}>{compact(tot?.prompt_tokens)}</dd>
      </div>
    </dl>
  </div>
</section>

<style>
  .tiles {
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    gap: var(--sp-2);
  }
  .totals {
    grid-column: span 2;
    background: var(--raised);
    border: 1px solid var(--line-soft);
    border-radius: var(--r-tile);
    padding: 10px var(--sp-3) 8px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    min-width: 0;
  }
  .tlabel {
    font-size: var(--fs-xs);
    color: var(--muted);
  }
  dl {
    margin: 0;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: var(--sp-3);
  }
  dt {
    font-size: var(--fs-xs);
    color: var(--faint);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  dd {
    margin: 0;
    font-size: var(--fs-lg);
    font-weight: 500;
    line-height: 1.15;
    letter-spacing: -0.02em;
  }
  dl > div {
    min-width: 0;
  }
  .slots {
    display: inline-flex;
    gap: 3px;
    flex: none;
  }
  .slot {
    width: 9px;
    height: 18px;
    border-radius: 2px;
    border: 1px solid var(--line);
    background: transparent;
  }
  .slot.on {
    background: var(--accent);
    border-color: var(--accent);
  }
  .slots.grid {
    display: inline-grid;
    grid-template-columns: repeat(var(--cols), 6px);
    grid-auto-rows: 6px;
    gap: 2px;
  }
  .slots.grid .slot {
    width: 6px;
    height: 6px;
    border-radius: 1px;
  }
  .slots.grid.dense {
    grid-template-columns: repeat(var(--cols), 4px);
    grid-auto-rows: 4px;
    gap: 1px;
  }
  .slots.grid.dense .slot {
    width: 4px;
    height: 4px;
  }

  @media (max-width: 1280px) {
    .tiles {
      grid-template-columns: repeat(4, minmax(0, 1fr));
    }
    .totals {
      grid-column: 1 / -1;
    }
  }
  @media (max-width: 720px) {
    .tiles {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
    .totals {
      grid-column: 1 / -1;
    }
  }
</style>
