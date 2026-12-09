<script lang="ts">
  // 26 px 迷你曲线：主机各部件最近 5 分钟。数值按 0..1 归一，null 处断开。
  let { values, tone = 'cpu' }: { values: (number | null)[]; tone?: 'cpu' | 'mem' | 'gpu' | 'gtt' | 'npu' } =
    $props();

  const W = 100;
  const H = 24;

  const path = $derived.by(() => {
    const v = values;
    if (v.length < 2) return '';
    let d = '';
    let pen = false;
    for (let i = 0; i < v.length; i++) {
      const val = v[i];
      if (val === null || val === undefined || !Number.isFinite(val)) {
        pen = false;
        continue;
      }
      const x = (i / (v.length - 1)) * W;
      const y = H - 2 - Math.max(0, Math.min(1, val)) * (H - 4);
      d += `${pen ? 'L' : 'M'}${x.toFixed(2)},${y.toFixed(2)}`;
      pen = true;
    }
    return d;
  });
</script>

<svg class="spark" viewBox="0 0 {W} {H}" preserveAspectRatio="none" aria-hidden="true">
  <path class="line {tone}" d={path} />
</svg>

<style>
  .spark {
    display: block;
    width: 100%;
    height: 26px;
  }
  .line {
    fill: none;
    stroke: var(--s1);
    stroke-width: 1.5;
    vector-effect: non-scaling-stroke;
    stroke-linejoin: round;
  }
  .line.mem {
    stroke: var(--s4);
  }
  .line.gpu {
    stroke: var(--s2);
  }
  .line.gtt {
    stroke: var(--s3);
  }
  .line.npu {
    stroke: var(--s5);
  }
</style>
