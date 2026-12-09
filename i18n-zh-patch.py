#!/usr/bin/env python3
"""本地化补丁: 把 halogen-dashboard 的界面文案从英文改为简体中文。

用法:
    python3 /opt/halogen-dashboard/i18n-zh-patch.py [--check]

说明:
- 幂等: 已汉化的条目不会重复替换, 再次运行输出 SKIP。
- 上游 git pull 覆盖源码后, 重新运行本脚本即可恢复汉化。
- 原始英文源码备份在 web/src.en.bak 与 crates/collector/src.en.bak。
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))

PATCHES = {
    "web/src/App.svelte": [
        ("{ id: 'cache', title: 'Prompt cache' }", "{ id: 'cache', title: '提示缓存' }"),
        ("{ id: 'kv', title: 'KV pool' }", "{ id: 'kv', title: 'KV 池' }"),
        ("{ id: 'log', title: 'Event log' }", "{ id: 'log', title: '事件日志' }"),
        ("Skip to live values", "跳到实时数据"),
        ('aria-label="Arrange the page"', 'aria-label="页面布局"'),
        ("Drag a block by ", "拖动区块的 "),
        ("or use the arrows, pick a width, or hide what you do not need. Saved in this browser.",
         "，或用箭头调整、选宽度，或隐藏不需要的部分。设置保存在本浏览器。"),
        (">Reset to default</button>", ">恢复默认</button>"),
        (">Done</button>", ">完成</button>"),
        ('aria-label="Chart key"', 'aria-label="图表图例"'),
        ('class="k-outage" aria-hidden="true"></i>Outage<', 'class="k-outage" aria-hidden="true"></i>中断<'),
        ('class="k-degraded" aria-hidden="true"></i>Degraded<', 'class="k-degraded" aria-hidden="true"></i>降级<'),
        ('class="k-restart" aria-hidden="true"></i>Restart<', 'class="k-restart" aria-hidden="true"></i>重启<'),
        ("'One-minute Rollups: lines show the mean, shaded bands reach the maximum'",
         "'按分钟汇总：折线为均值，阴影带为峰值'"),
        ("'Raw Samples, 30 s rate window'", "'原始采样，30 秒速率窗口'"),
        ('aria-label="Charts and details"', 'aria-label="图表与明细"'),
        ("', one-minute Rollups'", "'，按分钟汇总'"),
    ],
    "web/src/components/Chart.svelte": [
        ('        Latest\n', '        最新\n'),
        ('>estimated</span', '>估算</span'),
        ('title="Halogen credits a request\'s tokens when it finishes. The Collector spreads them back over the run time, so this line is an estimate."',
         'title="Halogen 在请求完成时计入 token；采集器将其摊回整个运行时长，因此这条线是估算值。"'),
        ('max {l.fmt(valueAt(l.maxOf, idx))}', '峰值 {l.fmt(valueAt(l.maxOf, idx))}'),
        ('{#if dash.loading}Loading data for {dash.rangeDef.name.toLowerCase()}…{:else if dash.isLive}Waiting for Samples from the Collector…{:else}No Samples in this range. Select a shorter range or check the Collector.{/if}',
         '{#if dash.loading}正在加载{dash.rangeDef.name}数据…{:else if dash.isLive}等待采集器采样…{:else}此区间没有采样，请选择更短的时间范围或检查采集器。{/if}'),
    ],
    "web/src/components/Block.svelte": [
        ("Drag to move", "拖动以移动"),
        ("Move {block.title} earlier", "将 {block.title} 上移"),
        ("Move {block.title} later", "将 {block.title} 下移"),
        ("Move earlier", "上移"),
        ("Move later", "下移"),
        ("Width of {block.title}", "{block.title} 的宽度"),
    ],
    "web/src/components/Header.svelte": [
        ("'Live' : dash.conn === 'reconnecting' ? 'Reconnecting' : 'Connecting'", "'实时' : dash.conn === 'reconnecting' ? '重连中' : '连接中'"),
        ("label: 'System theme'", "label: '跟随系统'"),
        ("label: 'Dark theme'", "label: '深色主题'"),
        ("label: 'Light theme'", "label: '浅色主题'"),
        ("'No data'", "'暂无数据'"),
        ("<dt>Model</dt>", "<dt>模型</dt>"),
        ("<dt>Version</dt>", "<dt>版本</dt>"),
        ("<dt>Uptime</dt>", "<dt>运行时长</dt>"),
        ("<dt>Halogen URL</dt>", "<dt>Halogen 地址</dt>"),
        ("<dt>Last Scrape</dt>", "<dt>上次抓取</dt>"),
        ('<legend class="sr-only">Time range</legend>', '<legend class="sr-only">时间范围</legend>'),
        ('<legend class="sr-only">Theme</legend>', '<legend class="sr-only">主题</legend>'),
        ("Connected to the Collector stream", "已连接采集器数据流"),
        ("The Collector stream is not connected", "采集器数据流未连接"),
        ("Move, size and hide the blocks of the page", "移动、调整大小并隐藏页面区块"),
        (">Arrange</button", ">布局</button"),
    ],
    "web/src/components/Panels.svelte": [
        ("The engine has not reported prompt-cache numbers recently. Values can be out of date.", "引擎最近未上报提示缓存数据，数值可能已过期。"),
        (">Prompt cache</h2>", ">提示缓存</h2>"),
        ("Scraped {ago(", "抓取于 {ago("),
        ('label="Prompt cache entries"', 'label="提示缓存条目数"'),
        ('label="Prompt cache size as a share of the cap"', 'label="提示缓存大小占上限比例"'),
        ("<dt>Hits</dt>", "<dt>命中</dt>"),
        ("<dt>Misses</dt>", "<dt>未命中</dt>"),
        ("Hit rate since start", "启动以来命中率"),
        ("Token hit rate since start", "启动以来 Token 命中率"),
        ("<dt>Evicted</dt>", "<dt>已淘汰</dt>"),
        ("<dt>Refused</dt>", "<dt>已拒绝</dt>"),
        ("Prompt tokens saved", "节省的提示 Token"),
        ("Last-message rewrites", "末条消息重写"),
        ("Disk tier", "磁盘层"),
        ("Disk hits", "磁盘命中"),
        ("Disk cut-backs", "磁盘回退"),
        ("Stats age", "统计数据时延"),
        (", values can be out of date", "，数值可能已过期"),
        ("No /cache Scrape yet.", "尚无 /cache 抓取数据。"),
        ("No /health Scrape yet.", "尚无 /health 抓取数据。"),
        (">KV pool</h2>", ">KV 池</h2>"),
        ("<dt>Used</dt>", "<dt>已用</dt>"),
        ("<dt>Positions</dt>", "<dt>位置数</dt>"),
        ("<dt>Reserved</dt>", "<dt>已预留</dt>"),
        ("<dt>Busy regions</dt>", "<dt>忙碌区</dt>"),
        ("<dt>Held regions</dt>", "<dt>占用区</dt>"),
        ("Waiting for room", "等待空闲位"),
        ("<dt>Relocated</dt>", "<dt>已迁移</dt>"),
        ("<dt>Queued</dt>", "<dt>排队数</dt>"),
        ("<dt>Passes</dt>", "<dt>轮次</dt>"),
        ("<dt>Contexts</dt>", "<dt>上下文数</dt>"),
        (">Event log</h2>", ">事件日志</h2>"),
        ('label="KV pool use"', 'label="KV 池使用率"'),
        ("Events, newest first", "事件，最新在前"),
        ("'Newest 100'", "'最新 100 条'"),
        ("in this range", "在此区间"),
        ("'Not loaded'", "'未加载'"),
        ("'Loaded'", "'已加载'"),
        ("return 'Restart';", "return '重启';"),
        ("return 'Outage started';", "return '中断开始';"),
        ("return 'Outage ended';", "return '中断结束';"),
        ("return `Status ${e.from ? STATUS_LABEL[e.from] : DASH} to ${e.to ? STATUS_LABEL[e.to] : DASH}`;",
         "return `状态 ${e.from ? STATUS_LABEL[e.from] : DASH} → ${e.to ? STATUS_LABEL[e.to] : DASH}`;"),
        ("Halogen reports no NPU.", "Halogen 未报告 NPU。"),
        ("No Restarts, Outages or Status changes ", "无重启、中断或状态变更 "),
        ("{int(info.slots)} Slots of {compact(info.slot_ctx)} positions",
         "{int(info.slots)} 槽位 · {compact(info.slot_ctx)} 上下文"),
    ],
    "web/src/components/Tiles.svelte": [
        (">Totals, {dash.rangeDef.name.toLowerCase()}", ">合计 · {dash.rangeDef.name.toLowerCase()}"),
        ("<dt>Requests</dt>", "<dt>请求数</dt>"),
        ("<dt>Tokens generated</dt>", "<dt>生成 Token 数</dt>"),
        ("<dt>Prompt tokens</dt>", "<dt>提示 Token 数</dt>"),
        ('aria-label="Live values"', 'aria-label="实时值"'),
        ('label="Generation speed"', 'label="生成速度"'),
        ('label="Throughput"', 'label="吞吐"'),
        ('label="Prefill speed"', 'label="预填充速度"'),
        ('label="Prefill throughput"', 'label="预填充吞吐"'),
        ('label="Busy Slots"', 'label="忙碌槽位"'),
        ('label="Queued requests"', 'label="排队请求"'),
        ('label="Oldest request age"', 'label="最老请求时长"'),
        ('label="KV pool use"', 'label="KV 池使用率"'),
        ('label="Prompt-cache hit rate"', 'label="提示缓存命中率"'),
        ('label="Draft acceptance"', 'label="草稿接受率"'),
        ('label="Requests/min"', 'label="请求/分钟"'),
        ('label="Mean service time"', 'label="平均服务时长"'),
    ],
    "web/src/components/Tile.svelte": [
        (">Saturated</span>", ">已饱和</span>"),
    ],
    "web/src/lib/status.ts": [
        ("{ up: 'Up', degraded: 'Degraded', down: 'Down' }", "{ up: '正常', degraded: '降级', down: '中断' }"),
        ("'Waiting for the first Sample'", "'等待首个采样'"),
        ("`Scrapes fail since ${clockTime(info.last_scrape_ok)}`", "`自 ${clockTime(info.last_scrape_ok)} 起抓取失败`"),
        ("'Scrapes fail'", "'抓取失败'"),
        ("'engine does not respond'", "'引擎无响应'"),
        ("'Engine or NPU reports a fault'", "'引擎或 NPU 报告故障'"),
        ("'Engine and NPU report ok'", "'引擎与 NPU 状态正常'"),
    ],
    "web/src/lib/format.ts": [
        ("if (d < 1500) return 'now';", "if (d < 1500) return '刚刚';"),
        ("return `${s} s ago`;", "return `${s} 秒前`;"),
        ("return `${m} min ago`;", "return `${m} 分钟前`;"),
        ("return `${h} h ago`;", "return `${h} 小时前`;"),
        ("return `${Math.round(h / 24)} d ago`;", "return `${Math.round(h / 24)} 天前`;"),
        ("if (s < 60) return `${s} s`;", "if (s < 60) return `${s} 秒`;"),
        ("if (m < 60) return `${m} min ${s % 60} s`;", "if (m < 60) return `${m} 分 ${s % 60} 秒`;"),
        ("if (h < 24) return `${h} h ${m % 60} min`;", "if (h < 24) return `${h} 小时 ${m % 60} 分`;"),
        ("return `${d} d ${h % 24} h`;", "return `${d} 天 ${h % 24} 小时`;"),
        ("return `${m} min ${s} s`;", "return `${m} 分 ${s} 秒`;"),
        ("return `${(v < 10 ? nf2 : nf1).format(v)} s`;", "return `${(v < 10 ? nf2 : nf1).format(v)} 秒`;"),
        ("return [nf0.format(v), 's'];", "return [nf0.format(v), '秒'];"),
        ("if (v < 100) return [(v < 10 ? nf2 : nf1).format(v), 's'];", "if (v < 100) return [(v < 10 ? nf2 : nf1).format(v), '秒'];"),
        ("if (!ok(v)) return [DASH, 's'];", "if (!ok(v)) return [DASH, '秒'];"),
    ],
    "web/src/lib/charts.ts": [
        ("title: 'Generation speed and Throughput'", "title: '生成速度与吞吐'"),
        ("title: 'Prefill speed and Prefill throughput'", "title: '预填充速度与预填充吞吐'"),
        ("title: 'Busy Slots, Queued requests and Waiting for room'", "title: '忙碌槽位、排队请求与等待空闲位'"),
        ("title: 'KV pool use: live requests and prompt cache'", "title: 'KV 池使用率：实时请求与提示缓存'"),
        ("title: 'Prompt-cache hit rates and Draft acceptance'", "title: '提示缓存命中率与草稿接受率'"),
        ("title: 'Requests/min, Mean service time and Oldest request age'", "title: '请求/分钟、平均服务时长与最老请求时长'"),
        ("title: 'Prompt-cache activity'", "title: '提示缓存活动'"),
        ("label: 'Generation speed'", "label: '生成速度'"),
        ("label: 'Throughput'", "label: '吞吐'"),
        ("label: 'Prefill speed'", "label: '预填充速度'"),
        ("label: 'Prefill throughput'", "label: '预填充吞吐'"),
        ("label: 'Busy Slots'", "label: '忙碌槽位'"),
        ("label: 'Queued requests'", "label: '排队请求'"),
        ("label: 'Waiting for room'", "label: '等待空闲位'"),
        ("label: 'KV pool use'", "label: 'KV 池使用率'"),
        ("label: 'Reserved'", "label: '已预留'"),
        ("label: 'Prompt-cache hit rate'", "label: '提示缓存命中率'"),
        ("label: 'Cache lookup hit rate'", "label: '缓存查找命中率'"),
        ("label: 'Draft acceptance'", "label: '草稿接受率'"),
        ("label: 'Requests/min'", "label: '请求/分钟'"),
        ("label: 'Mean service time'", "label: '平均服务时长'"),
        ("label: 'Oldest request age'", "label: '最老请求时长'"),
        ("label: 'Prompt-cache size'", "label: '提示缓存大小'"),
        ("label: 'Evictions/min'", "label: '淘汰/分钟'"),
        ("label: 'Last-message rewrites/min'", "label: '末条消息重写/分钟'"),
        ("label: 'Disk hits/min'", "label: '磁盘命中/分钟'"),
        ("label: 'Disk cut-backs/min'", "label: '磁盘回退/分钟'"),
        ("unit: 'count'", "unit: '个'"),
        ("unit: 'requests/min'", "unit: '请求/分钟'"),
        ("unit: 'per min'", "unit: '每分钟'"),
        ("unit: 'bytes'", "unit: '字节'"),
        ("unit: 's'", "unit: '秒'"),
        ("`${rate(v)} tokens/s`", "`${rate(v)} token/秒`"),
        ("`${rate(v)}/min`", "`${rate(v)}/分钟`"),
        ("unit: 'tokens/s'", "unit: 'token/秒'"),
        ("`${compact(v)} s`", "`${compact(v)} 秒`"),
    ],
    "web/src/lib/store.svelte.ts": [
        ("label: 'Live 5m', name: 'Live, last 5 minutes'", "label: '实时 5m', name: '实时，最近 5 分钟'"),
        ("name: 'Last 15 minutes'", "name: '最近 15 分钟'"),
        ("name: 'Last hour'", "name: '最近 1 小时'"),
        ("name: 'Last 6 hours'", "name: '最近 6 小时'"),
        ("name: 'Last 24 hours'", "name: '最近 24 小时'"),
        ("name: 'Last 7 days'", "name: '最近 7 天'"),
        ("name: 'Last 30 days'", "name: '最近 30 天'"),
    ],
    "web/src/lib/layout.svelte.ts": [
        ("name: 'Quarter width'", "name: '四分之一宽'"),
        ("name: 'Third width'", "name: '三分之一宽'"),
        ("name: 'Half width'", "name: '一半宽'"),
        ("label: 'Full', name: 'Full width'", "label: '全', name: '全宽'"),
    ],
    "crates/collector/src/collector.rs": [
        ("one job has held the NPU for 95 s", "有任务已占用 NPU 达 95 秒"),
        ("PING timeout", "PING 超时"),
        ("from must not be after to", "from 不得晚于 to"),
    ],
}


def main() -> int:
    check_only = "--check" in sys.argv
    total_ok = total_skip = total_miss = 0
    misses = []
    for rel, pairs in PATCHES.items():
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            misses.append((rel, "<文件不存在>", ""))
            total_miss += 1
            continue
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        orig = text
        for old, new in pairs:
            if old in text:
                if check_only:
                    print(f"WOULD  {rel}: {old[:48]!r} -> {new[:28]!r}")
                else:
                    text = text.replace(old, new)
                total_ok += 1
            elif new in text:
                total_skip += 1
            else:
                total_miss += 1
                misses.append((rel, old, new))
        if not check_only and text != orig:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            print(f"PATCHED {rel}")
    print(f"\n命中={total_ok} 已汉化跳过={total_skip} 未命中={total_miss}")
    for rel, old, new in misses:
        print(f"  MISS {rel}: {old!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
