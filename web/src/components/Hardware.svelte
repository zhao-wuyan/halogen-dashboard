<script lang="ts">
  import { ago, bytes } from '../lib/format';
  import { HW_CARDS, HW_MIME, ghz } from '../lib/hardware';
  import { layout } from '../lib/layout.svelte';
  import { dash } from '../lib/store.svelte';
  import HardwareCard from './HardwareCard.svelte';

  const panelId = $props.id();
  const config = $derived(dash.host?.config);
  const sample = $derived(dash.host?.now);
  let open = $state(false);
  let drag = $state<string | null>(null);
  let trigger = $state<HTMLButtonElement | null>(null);
  let panel = $state<HTMLDivElement | null>(null);
  let top = $state(72);

  const onPage = (id: string) => layout.blocks.some((b) => b.id === id && b.placed && !b.hidden);

  function toggleCard(id: string) {
    if (onPage(id)) layout.unplace(id);
    else layout.place(id);
  }

  function startDrag(e: DragEvent, id: string) {
    if (!e.dataTransfer) return;
    e.dataTransfer.setData('text/plain', id);
    e.dataTransfer.setData(HW_MIME, id);
    e.dataTransfer.effectAllowed = 'copy';
    drag = id;
  }

  function placePanel() {
    const bar = trigger?.closest('header');
    if (bar) top = Math.max(8, Math.round(bar.getBoundingClientRect().bottom) + 8);
  }

  $effect(() => {
    const bar = trigger?.closest('header');
    if (!open || !bar) return;
    placePanel();
    const observer = new ResizeObserver(placePanel);
    observer.observe(bar);
    window.addEventListener('resize', placePanel);
    return () => {
      observer.disconnect();
      window.removeEventListener('resize', placePanel);
    };
  });

  const specs = $derived.by((): { label: string; name: string; detail: string }[] => {
    const c = config;
    if (!c) return [];
    const spec = (label: string, name: string, ...facts: (string | false)[]) => ({
      label,
      name,
      detail: facts.filter(Boolean).join(' · '),
    });
    const [disk = '', firmware = ''] = c.disk.split(/ \(fw (.*)\)$/);
    return [
      spec('处理器', c.cpu_model.replace(/\s+w\/\s+Radeon\b.*$/i, ''),
        c.cpu_cores > 0 && c.cpu_threads > 0 && `${c.cpu_cores} 核 / ${c.cpu_threads} 线程`,
        c.cpu_max_mhz > 0 && `最高 ${ghz(c.cpu_max_mhz)}`),
      spec('显卡', c.gpu_model, c.gpu_driver,
        c.gtt_total > 0 && `共享显存 ${bytes(c.gtt_total)}`,
        c.vram_total > 0 && `${c.gtt_total > 0 ? '固定显存窗口' : '显存'} ${bytes(c.vram_total)}`),
      spec('内存', c.mem_total ? bytes(c.mem_total) : '', c.swap_total > 0 && `交换空间 ${bytes(c.swap_total)}`),
      spec('NPU', c.npu_model, c.npu_driver, c.npu_fw && `固件 ${c.npu_fw}`, c.npu_pci),
      spec('主板', c.board, c.vendor, c.bios && `BIOS ${c.bios}`),
      spec('磁盘', disk, firmware && `固件 ${firmware}`),
    ].filter(({ name, detail }) => name || detail);
  });
</script>

<button
  bind:this={trigger}
  type="button"
  class="trigger"
  class:on={open}
  popovertarget={panelId}
  aria-expanded={open}
  aria-haspopup="dialog"
  aria-label="主机硬件"
  title="主机硬件：规格与实时监控"
>
  <svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">
    <rect x="4" y="4" width="8" height="8" rx="1.2" fill="none" stroke="currentColor" stroke-width="1.3" />
    <path d="M6.5 1.5v2M9.5 1.5v2M6.5 12.5v2M9.5 12.5v2M1.5 6.5h2M1.5 9.5h2M12.5 6.5h2M12.5 9.5h2"
      stroke="currentColor" stroke-width="1.3" stroke-linecap="round" />
  </svg>
</button>

<div
  bind:this={panel}
  id={panelId}
  class="panel"
  role="dialog"
  aria-label="主机硬件"
  popover="auto"
  onbeforetoggle={(e) => { if (e.newState === 'open') placePanel(); }}
  ontoggle={(e) => (open = e.newState === 'open')}
  style:--anchor-top={top + 'px'}
>
  <div class="head">
    <div class="heading">
      <h2>主机硬件</h2>
      <div class="meta">
        <span class="stamp" class:sampled={sample}>
          {sample ? `上次采集 · ${ago(sample.t, dash.now)}` : '等待采集器'}
        </span>
        {#if config?.kernel}<span class="kernel">内核 <code>{config.kernel}</code></span>{/if}
      </div>
    </div>
    <button type="button" class="close" aria-label="关闭硬件面板" onclick={() => { panel?.hidePopover(); trigger?.focus(); }}>
      <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="m4 4 8 8m0-8-8 8" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" /></svg>
    </button>
  </div>

  {#if open}
    <div class="body">
      <section class="spec-section" aria-label="硬件规格">
        <h3>硬件规格</h3>
        {#if specs.length}
          <dl class="specs">
            {#each specs as { label, name, detail } (label)}
              <div class="spec">
                <dt>{label}</dt>
                <dd>{name || detail}{#if name && detail}<span>{detail}</span>{/if}</dd>
              </div>
            {/each}
          </dl>
        {:else}
          <p class="empty">等待采集器读取硬件规格…</p>
        {/if}
      </section>

      <section class="monitors" aria-label="实时监控">
        <div class="section-head">
          <h3>实时监控</h3>
          <p>用「＋」添加卡片，也可拖到仪表盘</p>
        </div>
        <div class="cards">
          {#each HW_CARDS as card (card.blockId)}
            {@const placed = onPage(card.blockId)}
            {@const actionLabel = placed ? `从页面移除 ${card.title}` : `把 ${card.title} 添加到页面`}
            <div class="slot" class:dragging={drag === card.blockId} role="group"
              aria-label="{card.title} 监控卡片，可拖到页面" draggable="true"
              ondragstart={(e) => startDrag(e, card.blockId)} ondragend={() => (drag = null)}>
              <HardwareCard id={card.id}>
                <button type="button" class="add" class:placed aria-label={actionLabel}
                  aria-pressed={placed} title={actionLabel} onclick={() => toggleCard(card.blockId)}>
                  <svg width="14" height="14" viewBox="0 0 16 16" aria-hidden="true">
                    <path d={placed ? 'm3.5 8.5 3 3 6-6.5' : 'M8 3.5v9m-4.5-4.5h9'} fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
                  </svg>
                </button>
              </HardwareCard>
            </div>
          {/each}
        </div>
      </section>
    </div>
  {/if}
</div>

<style>
  .trigger, .close, .add {
    display: inline-grid;
    place-items: center;
    flex: none;
    padding: 0;
    color: var(--muted);
    background: var(--surface);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    cursor: pointer;
  }
  .trigger { width: 34px; height: 34px; }
  .close { width: 32px; height: 32px; }
  .trigger:hover, .close:hover, .add:hover {
    color: var(--text);
    background: var(--accent-soft);
  }
  .trigger.on {
    background: var(--accent);
    border-color: var(--accent);
    color: var(--accent-ink);
  }
  .panel {
    --gutter: clamp(8px, 2vw, var(--sp-5));
    position: fixed;
    inset: min(var(--anchor-top), 35dvh) var(--gutter) auto auto;
    margin: 0;
    width: min(920px, calc(100% - 2 * var(--gutter)));
    max-height: calc(100dvh - min(var(--anchor-top), 35dvh) - var(--gutter));
    padding: 0;
    overflow: hidden;
    color: var(--text);
    background: var(--surface);
    border: 1px solid var(--line);
    border-radius: calc(var(--r-card) + 4px);
    box-shadow: 0 20px 56px -16px rgb(10 5 23 / 0.45);
  }
  .panel:popover-open {
    display: flex;
    flex-direction: column;
  }
  .head {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: var(--sp-3);
    padding: 15px var(--sp-4) 13px;
    background: linear-gradient(120deg, var(--accent-soft), transparent 72%);
    border-bottom: 1px solid var(--line-soft);
  }
  .heading { min-width: 0; }
  .head h2 {
    font-size: 1.125rem;
    font-weight: 650;
  }
  .meta {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-1) var(--sp-3);
    margin-top: var(--sp-1);
    font-size: var(--fs-xs);
    color: var(--muted);
  }
  .stamp { display: inline-flex; align-items: center; gap: 6px; }
  .stamp::before {
    content: '';
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--faint);
  }
  .stamp.sampled::before { background: var(--up); }
  .kernel { overflow-wrap: anywhere; }
  .kernel code { color: var(--faint); }
  .body {
    min-height: 0;
    overflow: auto;
    overscroll-behavior: contain;
    padding: var(--sp-4);
  }
  h3 { font-size: var(--fs-sm); font-weight: 650; }
  .specs {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    margin: var(--sp-2) 0 0;
    gap: var(--sp-2);
  }
  .spec {
    padding: 10px 12px;
    min-width: 0;
    background: color-mix(in srgb, var(--raised) 55%, var(--surface));
    border: 1px solid var(--line-soft);
    border-radius: var(--r-tile);
    overflow-wrap: anywhere;
  }
  .spec dt { color: var(--muted); font-size: var(--fs-xs); }
  .spec dd { margin: 3px 0 0; font-size: var(--fs-sm); font-weight: 600; }
  .spec dd span {
    display: block;
    margin-top: 3px;
    color: var(--faint);
    font-size: var(--fs-xs);
    font-weight: 400;
  }
  .monitors {
    margin-top: var(--sp-4);
    padding-top: var(--sp-3);
    border-top: 1px solid var(--line-soft);
  }
  .section-head {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    justify-content: space-between;
    gap: var(--sp-1) var(--sp-3);
    margin-bottom: var(--sp-2);
  }
  .section-head p, .empty { font-size: var(--fs-xs); color: var(--faint); }
  .empty { margin-top: var(--sp-2); }
  .cards {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: var(--sp-2);
  }
  .slot { display: flex; min-width: 0; cursor: grab; }
  .slot.dragging { opacity: 0.5; cursor: grabbing; }
  .add { width: 26px; height: 26px; }
  .add.placed {
    color: var(--tone);
    background: color-mix(in srgb, var(--tone) 12%, var(--surface));
    border-color: transparent;
  }
  .add.placed:hover { border-color: var(--tone); }

  @media (max-width: 760px) {
    .specs, .cards { grid-template-columns: repeat(auto-fit, minmax(min(145px, 100%), 1fr)); }
  }
  @media (max-width: 420px) {
    .head, .body { padding-inline: var(--sp-3); }
  }
</style>
