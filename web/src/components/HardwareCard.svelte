<script lang="ts">
  import type { Snippet } from 'svelte';
  import { pct } from '../lib/format';
  import { hwSpark, hwView, HW_CARDS, type HwCardId } from '../lib/hardware';
  import { dash } from '../lib/store.svelte';
  import HostSpark from './HostSpark.svelte';

  let { id, variant = 'pop', children }: { id: HwCardId; variant?: 'pop' | 'grid'; children?: Snippet } = $props();
  const view = $derived(hwView(id, dash.host));
  const spark = $derived(variant === 'grid' ? hwSpark(id, dash.host) : []);
  const peak = $derived(spark.reduce<number | null>((max, { value }) =>
    value == null || !Number.isFinite(value) ? max : Math.max(max ?? value, value), null));
  const label = $derived(HW_CARDS.find((card) => card.id === id)?.title ?? id.toUpperCase());
  const ratio = $derived(view?.ratio);
</script>

<article class="hardware {id} {variant}" aria-label={`${label} 监控`}>
  <div class="head">
    <h3 class="label"><span></span>{label}</h3>
    <div class="head-meta">
      {#if view?.inlineHint}
        <button type="button" class="inline-hint" aria-label={view.inlineHint}>
          <svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.25" /><path d="M8 7.2v3.9M8 5.1v.1" /></svg>
          <span class="tooltip" role="tooltip">{view.inlineHint}</span>
        </button>
      {/if}
      {#if variant === 'grid'}
        <span class="window">近 5 分钟</span>
      {:else if children}
        {@render children()}
      {/if}
    </div>
  </div>

  {#if view}
    <div class="reading" title={view.hint}>
      <p class="value">
        <span class="num">{view.value}</span>
        {#if view.total}<span class="total">/ {view.total}</span>{/if}
      </p>
      {#if ratio != null}<span class="ratio"><span class="sr-only">占用 </span>{pct(ratio, variant === 'grid' ? 1 : 0)}</span>{/if}
    </div>
    {#if variant === 'pop'}
      {#if ratio != null}
        <div class="meter" aria-hidden="true">
          <span style:width={Math.max(0, Math.min(100, ratio * 100)) + '%'}></span>
        </div>
      {/if}
      {#if view.summary}<p class="summary">{view.summary}</p>{/if}
    {:else}
      {#if view.metrics.length > 0}
        <dl class="metrics" title={view.hint}>
          {#each view.metrics as metric (metric.label)}
            <div class="metric">
              <dt>{metric.label}</dt>
              <dd>{metric.value}</dd>
            </div>
          {/each}
        </dl>
      {/if}
    {/if}
  {:else}
    <p class="summary">等待采集器…</p>
  {/if}

  {#if variant === 'grid'}
    <div class="trend">
      {#if peak == null}<span class="no-trend">暂无趋势数据</span>{/if}
      <HostSpark points={spark} end={dash.host?.now.t ?? 0} />
      <div class="axis">
        <span>5 分钟前</span>
        {#if peak != null}<span class="peak">峰值 <strong>{pct(peak, 1)}</strong></span>{/if}
        <span>最新</span>
      </div>
    </div>
  {/if}
</article>

<style>
  .hardware {
    --tone: var(--s1);
    display: flex;
    flex: 1;
    flex-direction: column;
    min-width: 0;
  }
  .mem { --tone: var(--s4); }
  .gpu { --tone: var(--s2); }
  .gtt { --tone: var(--s3); }
  .npu { --tone: var(--s5); }
  .head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    min-width: 0;
    gap: 6px;
  }
  .head-meta {
    display: inline-flex;
    align-items: center;
    justify-content: flex-end;
    gap: 6px;
    min-width: 0;
  }
  .label {
    display: flex;
    align-items: center;
    gap: 7px;
    color: var(--muted);
    font-size: var(--fs-sm);
    font-weight: 600;
    line-height: 1.25;
  }
  .label span {
    width: 6px;
    height: 6px;
    flex: none;
    border-radius: 50%;
    background: var(--tone);
  }
  .reading {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    justify-content: space-between;
    gap: 4px 6px;
  }
  .value {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 1px 5px;
    min-width: 0;
    font-weight: 600;
    line-height: 1.1;
    letter-spacing: -0.025em;
  }
  .num, .total { white-space: nowrap; }
  .total {
    color: var(--muted);
    font-size: var(--fs-xs);
    font-weight: 400;
    letter-spacing: 0;
  }
  .ratio {
    padding: 1px 6px;
    color: var(--tone);
    background: color-mix(in srgb, var(--tone) 10%, transparent);
    border-radius: var(--r-pill);
    font-size: var(--fs-xs);
    font-weight: 600;
  }
  .pop {
    gap: 7px;
    padding: 8px 10px 10px;
    background: var(--raised);
    border: 1px solid var(--line-soft);
    border-radius: var(--r-tile);
  }
  .pop .label { font-size: var(--fs-xs); }
  .pop .value { flex-direction: column; font-size: 1.25rem; }
  .pop .reading { align-items: flex-end; }
  .meter {
    height: 3px;
    flex: none;
    margin-top: 1px;
    background: var(--line);
    border-radius: var(--r-pill);
    overflow: hidden;
  }
  .meter span { display: block; height: 100%; border-radius: inherit; background: var(--tone); }
  .summary { font-size: var(--fs-xs); color: var(--muted); }
  .grid {
    gap: 9px;
    min-height: 188px;
    padding: 12px var(--sp-3) 8px;
    border: 1px solid var(--line-soft);
    border-top-color: color-mix(in srgb, var(--tone) 36%, var(--line));
    border-radius: var(--r-card);
    background: var(--surface);
  }
  .grid .value { font-size: 1.85rem; }
  .window { color: var(--faint); font-size: var(--fs-xs); white-space: nowrap; }
  .inline-hint {
    position: relative;
    display: inline-flex;
    align-items: center;
    color: var(--faint);
    padding: 0;
    border: 0;
    background: transparent;
    cursor: help;
  }
  .inline-hint svg { width: 13px; height: 13px; fill: none; stroke: currentColor; stroke-width: 1.25; stroke-linecap: round; }
  .inline-hint:hover, .inline-hint:focus-visible { color: var(--text); }
  .inline-hint:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; border-radius: 50%; }
  .tooltip {
    position: absolute;
    z-index: 2;
    top: calc(100% + 6px);
    right: 0;
    width: max-content;
    max-width: min(240px, 70vw);
    padding: 6px 8px;
    color: var(--text);
    background: var(--raised);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    box-shadow: 0 6px 20px rgb(0 0 0 / .2);
    font-size: var(--fs-xs);
    font-weight: 400;
    line-height: 1.45;
    white-space: normal;
    opacity: 0;
    visibility: hidden;
    pointer-events: none;
  }
  .inline-hint:hover .tooltip, .inline-hint:focus-visible .tooltip { opacity: 1; visibility: visible; }
  .metrics {
    display: flex;
    align-items: flex-start;
    flex-wrap: wrap;
    gap: 5px 14px;
    margin: 0;
  }
  .metric { min-width: 0; }
  .metric dt { color: var(--faint); font-size: var(--fs-xs); }
  .metric dd { margin: 0; color: var(--text); font-size: var(--fs-sm); overflow-wrap: anywhere; }
  .trend { position: relative; flex: none; margin-top: auto; padding-top: 4px; }
  .no-trend {
    position: absolute;
    inset: 12px 0 auto;
    text-align: center;
    color: var(--faint);
    font-size: var(--fs-xs);
  }
  .axis {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 0 6px;
    padding-top: 4px;
    color: var(--faint);
    font-size: var(--fs-xs);
  }
  .peak strong { color: var(--tone); font-weight: 600; }
</style>
