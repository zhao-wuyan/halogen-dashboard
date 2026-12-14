<script lang="ts">
  // One movable block of the page. In Arrange mode it shows a bar to move, size and hide it.
  // It is also the drop target for hardware cards dragged out of the header popover.
  import type { Snippet } from 'svelte';
  import { isHwDrag, HW_MIME } from '../lib/hardware';
  import { layout, WIDTHS, type Block } from '../lib/layout.svelte';

  let { block, first, last, children }: { block: Block; first: boolean; last: boolean; children: Snippet } = $props();

  let over = $state(false);

  function onDragStart(e: DragEvent): void {
    e.dataTransfer?.setData('text/plain', block.id);
    if (e.dataTransfer) e.dataTransfer.effectAllowed = 'move';
  }
  function onDragOver(e: DragEvent): void {
    const card = isHwDrag(e);
    if (!layout.arranging && !card) return;
    e.preventDefault();
    if (e.dataTransfer) e.dataTransfer.dropEffect = card ? 'copy' : 'move';
    over = true;
  }
  function onDrop(e: DragEvent): void {
    const card = isHwDrag(e);
    if (!layout.arranging && !card) return;
    e.preventDefault();
    e.stopPropagation();
    over = false;
    const id = card ? e.dataTransfer?.getData(HW_MIME) : e.dataTransfer?.getData('text/plain');
    if (!id || id === block.id) return;
    if (card) layout.place(id, block.id);
    else layout.moveTo(id, block.id);
  }
</script>

{#if layout.arranging || !block.hidden}
  <div
    class="block w{block.width}"
    class:hardware={block.id.startsWith('hw-')}
    class:arranging={layout.arranging}
    class:hidden={block.hidden}
    class:over
    role="group"
    aria-label={layout.arranging ? block.title : undefined}
    ondragover={onDragOver}
    ondragleave={() => (over = false)}
    ondrop={onDrop}
  >
    {#if layout.arranging}
      <div class="abar">
        <span class="grip" draggable="true" ondragstart={onDragStart} role="img" aria-label="拖动以移动" title="拖动以移动">⠿</span>
        <span class="aname">{block.title}</span>
        <span class="actions">
          <button type="button" disabled={first} onclick={() => layout.step(block.id, -1)} aria-label="将 {block.title} 上移" title="上移">←</button>
          <button type="button" disabled={last} onclick={() => layout.step(block.id, 1)} aria-label="将 {block.title} 下移" title="下移">→</button>
          <span class="sizes" role="group" aria-label="{block.title} 的宽度">
            {#each WIDTHS as x (x.w)}
              <button type="button" class:on={block.width === x.w} aria-pressed={block.width === x.w} title={x.name} aria-label={x.name} onclick={() => layout.setWidth(block.id, x.w)}>{x.label}</button>
            {/each}
          </span>
          <button type="button" class="vis" aria-pressed={!block.hidden} onclick={() => layout.toggle(block.id)}>{block.hidden ? 'Show' : 'Hide'}</button>
        </span>
      </div>
    {/if}
    <div class="body" inert={layout.arranging && block.hidden}>
      {@render children()}
    </div>
  </div>
{/if}

<style>
  .block {
    position: relative;
    min-width: 0;
    display: flex;
    flex-direction: column;
  }
  .w3 {
    grid-column: span 3;
  }
  .hardware {
    align-self: stretch;
  }
  .w4 {
    grid-column: span 4;
  }
  .w6 {
    grid-column: span 6;
  }
  .w12 {
    grid-column: span 12;
  }
  .body {
    min-width: 0;
    display: flex;
    flex-direction: column;
    flex: 1;
  }
  .body > :global(*) {
    flex: 1;
  }
  .arranging {
    outline: 1px dashed var(--line);
    outline-offset: 2px;
    border-radius: var(--r-card);
  }
  .over {
    outline: 2px solid var(--accent);
  }
  .over::before {
    content: '放到这里';
    position: absolute;
    inset: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: var(--fs-sm);
    color: var(--accent);
    background: var(--accent-soft);
    border-radius: var(--r-card);
    pointer-events: none;
  }
  .hidden .body {
    opacity: 0.35;
  }
  .abar {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    padding: 0 0 var(--sp-1);
    font-size: var(--fs-xs);
    color: var(--muted);
  }
  .grip {
    cursor: grab;
    font-size: var(--fs-md);
    line-height: 1;
    padding: 2px 4px;
    border-radius: 4px;
    color: var(--text);
    background: var(--raised);
  }
  .aname {
    flex: 1;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .actions {
    display: inline-flex;
    gap: 4px;
    flex-wrap: wrap;
  }
  .sizes {
    display: inline-flex;
    gap: 2px;
  }
  button {
    font: inherit;
    font-size: var(--fs-xs);
    min-height: 24px;
    min-width: 26px;
    padding: 0 6px;
    border: 1px solid var(--line);
    border-radius: 4px;
    background: var(--surface);
    color: var(--text);
    cursor: pointer;
  }
  button:hover:not(:disabled) {
    background: var(--accent-soft);
  }
  button:disabled {
    opacity: 0.4;
    cursor: default;
  }
  button.on {
    background: var(--accent);
    color: var(--accent-ink);
    border-color: var(--accent);
  }
  button:focus-visible {
    outline: 2px solid var(--focus);
    outline-offset: 1px;
  }

  @media (max-width: 1280px) {
    .w3,
    .w4 {
      grid-column: span 6;
    }
    .w6 {
      grid-column: span 12;
    }
  }
  @media (max-width: 720px) {
    .block {
      grid-column: span 12;
    }
  }
</style>
