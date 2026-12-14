<script lang="ts">
  import { HW_WINDOW_MS, type HwPoint } from '../lib/hardware';

  let { points, end }: { points: HwPoint[]; end: number } = $props();
  const gradient = $props.id();
  const WIDTH = 100;
  const HEIGHT = 64;
  const TOP = 4;
  const BASE = 60;
  const rules = [TOP, (TOP + BASE) / 2, BASE];

  const geometry = $derived.by(() => {
    let line = '';
    let fill = '';
    let first: number | null = null;
    let last: { x: number; y: number; t: number } | null = null;
    let current: { x: number; y: number } | null = null;
    const close = () => {
      if (first != null && last != null && first !== last.x) fill += `L${last.x},${BASE}L${first},${BASE}Z`;
      first = null;
      last = null;
    };
    for (const { t, value } of points) {
      if (value == null || !Number.isFinite(value)) {
        close();
        continue;
      }
      // Normal samples arrive every 2 s. Leave an actual collection gap blank.
      if (last && t - last.t > 5_000) close();
      const x = Math.round(Math.max(0, Math.min(1, 1 - (end - t) / HW_WINDOW_MS)) * WIDTH * 100) / 100;
      const y = Math.round((BASE - Math.max(0, Math.min(1, value)) * (BASE - TOP)) * 100) / 100;
      if (first == null) {
        first = x;
        line += `M${x},${y}`;
        fill += `M${x},${BASE}L${x},${y}`;
      } else {
        line += `L${x},${y}`;
        fill += `L${x},${y}`;
      }
      last = { x, y, t };
      if (t === end) current = last;
    }
    close();
    return { line, fill, current };
  });
</script>

<div class="plot" aria-hidden="true">
  <svg viewBox="0 0 {WIDTH} {HEIGHT}" preserveAspectRatio="none">
    <defs>
      <linearGradient id={gradient} x1="0" x2="0" y1={TOP} y2={BASE} gradientUnits="userSpaceOnUse">
        <stop offset="0%" stop-opacity="0.27" />
        <stop offset="100%" stop-opacity="0.04" />
      </linearGradient>
    </defs>
    {#each rules as y (y)}
      <path class="rule" d={`M0,${y}H${WIDTH}`} />
    {/each}
    <path fill={`url(#${gradient})`} d={geometry.fill} />
    <path class="line" d={geometry.line} />
  </svg>
  {#if geometry.current}
    <span class="dot" style:left={(geometry.current.x / WIDTH) * 100 + '%'} style:top={(geometry.current.y / HEIGHT) * 100 + '%'}></span>
  {/if}
</div>

<style>
  .plot { position: relative; height: 64px; margin-inline: 3px; }
  svg { display: block; width: 100%; height: 100%; }
  stop { stop-color: var(--tone); }
  .rule, .line { fill: none; vector-effect: non-scaling-stroke; }
  .rule { stroke: var(--line-soft); stroke-width: 1; }
  .line { stroke: var(--tone); stroke-width: 1.5; stroke-linejoin: round; }
  .dot {
    position: absolute;
    width: 6px;
    height: 6px;
    transform: translate(-50%, -50%);
    border-radius: 50%;
    background: var(--tone);
    box-shadow: 0 0 0 2px var(--surface);
  }
</style>
