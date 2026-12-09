import { bytes, compact, pct, rate, seconds } from './format';
import type { SeriesField } from './types';

export type ColorVar = '--s1' | '--s2' | '--s3' | '--s4' | '--s5';

export interface LineDef {
  field: SeriesField;
  label: string;
  color: ColorVar;
  scale: string;
  fmt: (v: number | null) => string;
  stepped?: boolean;
  /** Faint line that shows the maximum in each Rollup. Only for Rollup data. */
  maxOf?: SeriesField;
  fill?: boolean;
  /**
   * The Collector estimates this line. Halogen credits a request's tokens when
   * the request finishes; the Collector spreads them back over the run time, so
   * the chart shows an estimate while the request runs.
   */
  estimated?: boolean;
}

export interface AxisDef {
  scale: string;
  side: 'left' | 'right';
  /** Short unit text for the axis. */
  unit: string;
  tick: (v: number) => string;
  /** Fixed range or minimum span. */
  range?: [number, number];
  minMax?: number;
  integer?: boolean;
  /** Byte values: round the range and the ticks to binary units (KiB, MiB, GiB). */
  binary?: boolean;
}

export interface ChartDef {
  id: string;
  title: string;
  lines: LineDef[];
  axes: AxisDef[];
  /** Use the full row of the chart grid. */
  wide?: boolean;
}

const tokS = (v: number | null) => (v === null ? rate(v) : `${rate(v)} token/秒`);
const pctTick = (v: number) => `${Math.round(v * 100)}%`;
const numTick = (v: number) => compact(v);
const secTick = (v: number) => (v < 1 && v > 0 ? `${Math.round(v * 1000)} ms` : `${compact(v)} 秒`);
const perMin = (v: number | null) => (v === null ? rate(v) : `${rate(v)}/分钟`);
const count = (v: number | null) => compact(v);
const tickNf = (d: number) => new Intl.NumberFormat('en-US', { maximumFractionDigits: d });
const BYTE_UNITS = ['B', 'KiB', 'MiB', 'GiB', 'TiB'];
/** Short binary size for an axis: 0, 512 MiB, 1.5 GiB. */
const byteTick = (v: number) => {
  if (v === 0) return '0';
  let x = v;
  let i = 0;
  while (Math.abs(x) >= 1024 && i < BYTE_UNITS.length - 1) {
    x /= 1024;
    i++;
  }
  return `${tickNf(Math.abs(x) < 10 && !Number.isInteger(x) ? 1 : 0).format(x)} ${BYTE_UNITS[i]}`;
};

export const CHARTS: ChartDef[] = [
  {
    id: 'gen',
    title: '生成速度与吞吐',
    lines: [
      { field: 'gen_speed', label: '生成速度', color: '--s1', scale: 'tps', fmt: tokS, fill: true },
      { field: 'throughput', label: '吞吐', color: '--s2', scale: 'tps', fmt: tokS, estimated: true },
    ],
    axes: [{ scale: 'tps', side: 'left', unit: 'token/秒', tick: numTick, minMax: 10 }],
  },
  {
    id: 'prefill',
    title: '预填充速度与预填充吞吐',
    lines: [
      { field: 'prefill_speed', label: '预填充速度', color: '--s1', scale: 'tps', fmt: tokS, fill: true },
      { field: 'prefill_throughput', label: '预填充吞吐', color: '--s2', scale: 'tps', fmt: tokS, estimated: true },
    ],
    axes: [{ scale: 'tps', side: 'left', unit: 'token/秒', tick: numTick, minMax: 10 }],
  },
  {
    id: 'slots',
    title: '忙碌槽位、排队请求与等待空闲位',
    lines: [
      {
        field: 'busy_slots',
        label: '忙碌槽位',
        color: '--s1',
        scale: 'n',
        fmt: (v) => compact(v),
        stepped: true,
        fill: true,
        maxOf: 'busy_slots_max',
      },
      {
        field: 'queued',
        label: '排队请求',
        color: '--s4',
        scale: 'n',
        fmt: (v) => compact(v),
        stepped: true,
        maxOf: 'queued_max',
      },
      {
        field: 'kv_waiting',
        label: '等待空闲位',
        color: '--s3',
        scale: 'n',
        fmt: count,
        stepped: true,
        maxOf: 'kv_waiting_max',
      },
    ],
    axes: [{ scale: 'n', side: 'left', unit: '个', tick: numTick, minMax: 4, integer: true }],
  },
  {
    id: 'kv',
    title: 'KV 池使用率：实时请求与提示缓存',
    lines: [
      { field: 'kv_use', label: 'KV 池使用率', color: '--s1', scale: 'pct', fmt: (v) => pct(v), maxOf: 'kv_use_max' },
      { field: 'kv_reserved_use', label: '已预留', color: '--s3', scale: 'pct', fmt: (v) => pct(v) },
      { field: 'kv_cache_use', label: '提示缓存', color: '--s5', scale: 'pct', fmt: (v) => pct(v), fill: true },
      { field: 'kv_live_use', label: '实时请求', color: '--s2', scale: 'pct', fmt: (v) => pct(v), fill: true },
    ],
    axes: [{ scale: 'pct', side: 'left', unit: '%', tick: pctTick, minMax: 1 }],
  },
  {
    id: 'cache',
    title: '提示缓存命中率与草稿接受率',
    lines: [
      { field: 'prompt_cache_hit_rate', label: '提示缓存命中率', color: '--s1', scale: 'pct', fmt: (v) => pct(v) },
      { field: 'cache_lookup_hit_rate', label: '缓存查找命中率', color: '--s5', scale: 'pct', fmt: (v) => pct(v) },
      { field: 'draft_acceptance', label: '草稿接受率', color: '--s2', scale: 'pct', fmt: (v) => pct(v) },
    ],
    axes: [{ scale: 'pct', side: 'left', unit: '%', tick: pctTick, range: [0, 1] }],
  },
  {
    id: 'req',
    title: '请求/分钟、平均服务时长与最老请求时长',
    lines: [
      { field: 'requests_per_min', label: '请求/分钟', color: '--s1', scale: 'rpm', fmt: (v) => (v === null ? compact(v) : `${rate(v)}/分钟`) },
      { field: 'mean_service_time', label: '平均服务时长', color: '--s2', scale: 'sec', fmt: (v) => seconds(v) },
      {
        field: 'busy_for',
        label: '最老请求时长',
        color: '--s3',
        scale: 'sec',
        fmt: (v) => seconds(v),
        maxOf: 'busy_for_max',
      },
    ],
    axes: [
      { scale: 'rpm', side: 'left', unit: '请求/分钟', tick: numTick, minMax: 1 },
      { scale: 'sec', side: 'right', unit: '秒', tick: secTick, minMax: 1 },
    ],
  },
  {
    id: 'cache-activity',
    title: '提示缓存活动',
    wide: true,
    lines: [
      { field: 'cache_bytes', label: '提示缓存大小', color: '--s1', scale: 'bytes', fmt: (v) => bytes(v), fill: true },
      { field: 'cache_evictions_per_min', label: '淘汰/分钟', color: '--s4', scale: 'pm', fmt: perMin },
      { field: 'cache_rewrites_per_min', label: '末条消息重写/分钟', color: '--s2', scale: 'pm', fmt: perMin },
      { field: 'cache_disk_hits_per_min', label: '磁盘命中/分钟', color: '--s5', scale: 'pm', fmt: perMin },
      { field: 'cache_disk_cut_backs_per_min', label: '磁盘回退/分钟', color: '--s3', scale: 'pm', fmt: perMin },
    ],
    axes: [
      { scale: 'pm', side: 'left', unit: '每分钟', tick: numTick, minMax: 1 },
      { scale: 'bytes', side: 'right', unit: '字节', tick: byteTick, minMax: 1024 * 1024, binary: true },
    ],
  },
];
