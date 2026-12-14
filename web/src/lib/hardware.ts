// 主机硬件卡片：顶栏「硬件」弹层与下方布局区块共用这一份定义与格式化。
// 数据来自采集器自己读 /proc 与 /sys（GET /api/host 与 SSE 的 host 事件），
// 与 Halogen 的 /metrics 无关，所以引擎掉线时仍能刷新。
import { bytes, pct, DASH } from './format';
import type { Host } from './types';
import type { Width } from './layout.svelte';

export type HwCardId = 'cpu' | 'mem' | 'gpu' | 'gtt' | 'npu';

export interface HwCardDef {
  id: HwCardId;
  /** 弹层与布局区块的标题 */
  title: string;
  /** 布局区块 id，与 layout 的 defaults 对应 */
  blockId: string;
  width: Width;
}

export const HW_CARDS: HwCardDef[] = [
  { id: 'cpu', title: 'CPU', blockId: 'hw-cpu', width: 4 },
  { id: 'mem', title: '内存', blockId: 'hw-mem', width: 4 },
  { id: 'gpu', title: 'GPU', blockId: 'hw-gpu', width: 4 },
  { id: 'gtt', title: '显存（共享）', blockId: 'hw-gtt', width: 4 },
  { id: 'npu', title: 'NPU', blockId: 'hw-npu', width: 4 },
];

/** 拖拽载荷：区分硬件卡片与区块重排。 */
export const HW_MIME = 'application/x-halogen-hw';

export function hwCardOf(blockId: string): HwCardDef | null {
  return HW_CARDS.find((c) => c.blockId === blockId) ?? null;
}

export function isHwDrag(e: DragEvent): boolean {
  return !!e.dataTransfer && Array.from(e.dataTransfer.types).includes(HW_MIME);
}

export const ghz = (mhz: number | null | undefined): string => (mhz ? `${(mhz / 1000).toFixed(2)} GHz` : DASH);
export const watts = (w: number | null | undefined): string => (w ? `${w.toFixed(0)} W` : DASH);
export const celsius = (t: number | null | undefined): string => (t ? `${Math.round(t)} °C` : DASH);
export const share = (a: number | null | undefined, b: number | null | undefined): number | null =>
  a != null && b ? a / b : null;
export const part = (v: number | null | undefined, base: number): number | null => (v == null ? null : v / base);
// amdxdna 驱动只报电源状态（runtime PM），没有利用率计数器。
export const npuState = (s: string | null | undefined): string =>
  s === 'active' ? '运行' : s === 'suspended' ? '休眠' : (s ?? '未知');

export interface HwView {
  title: string;
  /** 主数值，已带单位 */
  value: string;
  total?: string;
  /** 实时读数的补充指标；主页面逐项显示，弹层只显示摘要。 */
  metrics: { label: string; value: string }[];
  summary: string;
  /** 0..1 的占用比例；内存与共享显存才有总量。 */
  ratio?: number;
  /** Compact annotation shown in the card header, without a dedicated row. */
  inlineHint?: string;
  hint?: string;
}

/** 一张卡片当前要显示的文字；没有读数时返回 null。 */
export function hwView(id: HwCardId, host: Host | null): HwView | null {
  const n = host?.now;
  if (!n) return null;
  const metric = (label: string, value: string) => ({ label, value });
  const summaryOf = (...values: string[]) => values.filter((value) => value !== DASH).join(' · ');
  switch (id) {
    case 'cpu':
      return {
        title: 'CPU',
        value: pct(part(n.cpu_pct, 100), 0),
        summary: summaryOf(ghz(n.cpu_mhz), celsius(n.cpu_temp_c)),
        metrics: [
          metric('频率', ghz(n.cpu_mhz)),
          metric('温度', celsius(n.cpu_temp_c)),
          metric('负载（1 / 5 / 15 分钟）', `${n.load1.toFixed(2)} / ${n.load5.toFixed(2)} / ${n.load15.toFixed(2)}`),
        ],
      };
    case 'mem':
      return {
        title: '内存',
        value: bytes(n.mem_used_phys),
        total: n.mem_total ? bytes(n.mem_total) : undefined,
        ratio: share(n.mem_used_phys, n.mem_total) ?? undefined,
        // 应用 + 缓存 = 已用（物理口径）。空闲不含可回收缓存，三项相加才是总量。
        summary: `空闲 ${bytes(n.mem_total - n.mem_used_phys)}`,
        metrics: [
          metric('应用', bytes(n.mem_app)),
          metric('缓存', bytes(n.mem_cache)),
          metric('空闲', bytes(n.mem_total - n.mem_used_phys)),
        ],
        inlineHint: n.swap_used ? `交换 ${bytes(n.swap_used)}` : undefined,
        hint: `应用 ${bytes(n.mem_app)} + 缓存 ${bytes(n.mem_cache)} + 空闲 ${bytes(n.mem_total - n.mem_used_phys)} = 总量 ${bytes(n.mem_total)}。缓存里主要是模型权重和 N-gram 表，理论上可回收，所以 Linux 的口径把可回收到 ${bytes(n.mem_available)} 也算作可用；实际回收会掉速，别按这个数塞新模型。`,
      };
    case 'gpu':
      return {
        title: 'GPU',
        value: pct(part(n.gpu_pct, 100), 0),
        summary: summaryOf(watts(n.gpu_power_w), celsius(n.gpu_temp_c)),
        metrics: [
          metric('功耗', watts(n.gpu_power_w)),
          metric('温度', celsius(n.gpu_temp_c)),
          metric('频率', ghz(n.gpu_mhz)),
        ],
      };
    case 'gtt':
      return {
        title: '显存（共享）',
        value: bytes(n.gtt_used),
        total: n.gtt_total ? bytes(n.gtt_total) : undefined,
        ratio: share(n.gtt_used, n.gtt_total) ?? undefined,
        summary: n.vram_total ? `固定窗口 ${bytes(n.vram_used)}` : '',
        metrics: n.vram_total ? [metric('固定显存窗口', `${bytes(n.vram_used)} / ${bytes(n.vram_total)}`)] : [],
      };
    case 'npu':
      return {
        title: 'NPU',
        value: n.npu_active_pct === null ? npuState(n.npu_status) : pct(n.npu_active_pct, 0),
        summary: n.npu_active_pct == null ? '按通电时间估算' : `${npuState(n.npu_status)} · 通电占比`,
        metrics: n.npu_active_pct == null ? [] : [metric('电源状态', npuState(n.npu_status))],
        inlineHint: '按通电时间估算，不是 NPU 利用率',
      };
  }
}

export const HW_WINDOW_MS = 5 * 60_000;

export interface HwPoint {
  t: number;
  value: number | null;
}

/** 用真实时间定位图上的点；采集器刚启动时，不把几秒的数据拉伸成 5 分钟。 */
export function hwSpark(id: HwCardId, host: Host | null): HwPoint[] {
  return host ? host.series.filter(({ t }) => t >= host.now.t - HW_WINDOW_MS).map((p) => ({ t: p.t, value: p[id] })) : [];
}
