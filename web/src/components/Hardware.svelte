<script lang="ts">
  // 主机硬件：静态配置 + CPU / 内存 / GPU / 显存 / NPU 的实时读数与 5 分钟曲线。
  // 数据来自采集器自己读 /proc 与 /sys（GET /api/host 与 SSE 的 host 事件），
  // 与 Halogen 的 /metrics 无关，所以引擎掉线时仍能刷新。
  import { ago, bytes, pct } from '../lib/format';
  import { dash } from '../lib/store.svelte';
  import HostSpark from './HostSpark.svelte';

  const h = $derived(dash.host);
  const n = $derived(h?.now ?? null);
  const c = $derived(h?.config ?? null);
  const now = $derived(dash.now);
  const series = $derived(h?.series ?? []);
  const col = (k: 'cpu' | 'mem' | 'gpu' | 'gtt' | 'npu'): (number | null)[] => series.map((p) => p[k]);

  const ghz = (mhz: number | null | undefined): string => (mhz ? `${(mhz / 1000).toFixed(2)} GHz` : '—');
  const watts = (w: number | null | undefined): string => (w ? `${w.toFixed(0)} W` : '—');
  const celsius = (t: number | null | undefined): string => (t ? `${Math.round(t)} °C` : '—');
  const share = (a: number | null | undefined, b: number | null | undefined): number | null => (a != null && b ? a / b : null);
  const part = (v: number | null | undefined, base: number): number | null => (v == null ? null : v / base);
  // The amdxdna driver only reports the power state (runtime PM), not a utilisation counter.
  const npuState = (s: string | null): string => (s === 'active' ? '运行' : s === 'suspended' ? '休眠' : (s ?? '未知'));

  const specs = $derived.by((): [string, string][] => {
    const cfg = c;
    if (!cfg) return [];
    const rows: [string, string][] = [
      ['处理器', [cfg.cpu_model, `${cfg.cpu_cores} 核 / ${cfg.cpu_threads} 线程`, cfg.cpu_max_mhz ? `最高 ${ghz(cfg.cpu_max_mhz)}` : ''].filter(Boolean).join(' · ')],
      ['内存', [bytes(cfg.mem_total), cfg.swap_total ? `交换 ${bytes(cfg.swap_total)}` : ''].filter(Boolean).join(' · ')],
      ['主板', [cfg.board, cfg.vendor, cfg.bios ? `BIOS ${cfg.bios}` : ''].filter(Boolean).join(' · ')],
      ['显卡', [cfg.gpu_model, cfg.gpu_driver, cfg.gtt_total ? `${bytes(cfg.gtt_total)} 共享显存` : '', cfg.vram_total ? `${bytes(cfg.vram_total)} 独立窗口` : ''].filter(Boolean).join(' · ')],
      ['NPU', [cfg.npu_model, cfg.npu_driver, cfg.npu_fw ? `固件 ${cfg.npu_fw}` : '', cfg.npu_pci].filter(Boolean).join(' · ')],
      ['磁盘', cfg.disk],
      ['内核', cfg.kernel],
    ];
    return rows.filter(([, v]) => v);
  });
</script>

{#if n && c}
  <section class="hw" aria-labelledby="hw-title">
    <header class="head">
      <h2 id="hw-title">主机硬件</h2>
      <p class="stamp">采集于 {ago(n.t, now)}</p>
    </header>

    <dl class="specs">
      {#each specs as [label, value] (label)}
        <div class="spec">
          <dt>{label}</dt>
          <dd title={value}>{value}</dd>
        </div>
      {/each}
    </dl>

    <div class="cards">
      <div class="card">
        <p class="label">CPU</p>
        <p class="value">{pct(part(n.cpu_pct, 100), 0)}</p>
        <p class="detail">{ghz(n.cpu_mhz)} · {celsius(n.cpu_temp_c)} · 负载 {n.load1.toFixed(1)} / {n.load5.toFixed(1)} / {n.load15.toFixed(1)}</p>
        <HostSpark values={col('cpu')} tone="cpu" />
      </div>

      <div class="card">
        <p class="label">内存</p>
        <p class="value">{bytes(n.mem_used_phys)}<span class="of"> / {bytes(n.mem_total)}</span></p>
        <p class="detail">应用 {bytes(n.mem_app)} · 缓存 {bytes(n.mem_cache)} · 可用 {bytes(n.mem_available)}{#if n.swap_used} · 交换 {bytes(n.swap_used)}{/if}</p>
        <HostSpark values={col('mem')} tone="mem" />
      </div>

      <div class="card">
        <p class="label">GPU</p>
        <p class="value">{pct(part(n.gpu_pct, 100), 0)}</p>
        <p class="detail">{watts(n.gpu_power_w)} · {celsius(n.gpu_temp_c)} · {ghz(n.gpu_mhz)}</p>
        <HostSpark values={col('gpu')} tone="gpu" />
      </div>

      <div class="card">
        <p class="label">显存（共享）</p>
        <p class="value">{pct(share(n.gtt_used, n.gtt_total), 0)}</p>
        <p class="detail">{bytes(n.gtt_used)} / {bytes(n.gtt_total)} · 独立窗口 {bytes(n.vram_used)} / {bytes(n.vram_total)}</p>
        <HostSpark values={col('gtt')} tone="gtt" />
      </div>

      <div class="card">
        <p class="label">NPU</p>
        <p class="value">{n.npu_active_pct === null ? npuState(n.npu_status) : pct(n.npu_active_pct, 0)}</p>
        <p class="detail">{npuState(n.npu_status)} · 通电时间占比（硬件无利用率计数器）</p>
        <HostSpark values={col('npu')} tone="npu" />
      </div>
    </div>
  </section>
{:else}
  <section class="hw" aria-hidden="true">
    <p class="empty">等待采集器读取主机硬件…</p>
  </section>
{/if}

<style>
  .hw {
    background: var(--surface);
    border: 1px solid var(--line-soft);
    border-radius: var(--r-card);
    padding: var(--sp-3) var(--sp-4) var(--sp-4);
    display: flex;
    flex-direction: column;
    gap: var(--sp-3);
    min-width: 0;
  }
  .head {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: var(--sp-3);
  }
  .head h2 {
    font-size: var(--fs-md);
    font-weight: 600;
    margin: 0;
    letter-spacing: -0.01em;
  }
  .stamp {
    margin: 0;
    font-size: var(--fs-xs);
    color: var(--faint);
    white-space: nowrap;
  }
  .specs {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(17rem, 1fr));
    gap: var(--sp-1) var(--sp-4);
    margin: 0;
  }
  .spec {
    display: flex;
    gap: var(--sp-2);
    align-items: baseline;
    min-width: 0;
    font-size: var(--fs-sm);
  }
  .spec dt {
    color: var(--muted);
    min-width: 3.5rem;
    flex: none;
  }
  .spec dd {
    margin: 0;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .cards {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(11rem, 1fr));
    gap: var(--sp-2);
  }
  .card {
    background: var(--raised);
    border: 1px solid var(--line-soft);
    border-radius: var(--r-tile);
    padding: 8px 10px 2px;
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
  }
  .label {
    margin: 0;
    font-size: var(--fs-xs);
    color: var(--muted);
    white-space: nowrap;
  }
  .value {
    margin: 0;
    font-size: var(--fs-lg);
    font-weight: 500;
    line-height: 1.15;
    letter-spacing: -0.02em;
    white-space: nowrap;
  }
  .of {
    font-size: var(--fs-xs);
    font-weight: 400;
    color: var(--muted);
    letter-spacing: 0;
  }
  .detail {
    margin: 0;
    font-size: var(--fs-xs);
    color: var(--faint);
    min-height: 2.4em;
    white-space: normal;
  }
  .empty {
    margin: 0;
    font-size: var(--fs-sm);
    color: var(--muted);
  }
</style>
