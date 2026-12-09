# halogen-dashboard 中文本地化说明

## 现状（2026-11-27 完成）
- 界面文案已全部改为简体中文，前端 `lang="zh-CN"`、标题「Halogen 监控面板」。
- 汉化脚本：`i18n-zh-patch.py`（171 条映射，幂等；重复运行输出「已汉化跳过」）。
- 原始英文源码备份：`web/src.en.bak`、`crates/collector/src.en.bak`。
- 已汉化范围：
  - 前端组件 `App/Block/Header/Panels/Tiles/Tile/Chart.svelte`
  - 前端库 `lib/{status,charts,format,store.svelte,layout.svelte}.ts`
  - 后端 `crates/collector/src/collector.rs`（引擎事件/错误消息）
  - `web/index.html`（lang + title）

## 上游更新后恢复汉化
```bash
cd /opt/halogen-dashboard
git pull                       # 若有上游更新
python3 i18n-zh-patch.py       # 幂等, 自动跳过已汉化
```

## 重建镜像并上线
```bash
cd /opt/halogen-dashboard
export https_proxy=http://127.0.0.1:7897 http_proxy=http://127.0.0.1:7897
podman build --network host -t localhost/halogen-dashboard:latest .
podman rm -f halogen-dashboard          # 必须先删旧容器, 否则 compose 复用旧镜像
systemctl restart halogen               # 重新拉起 compose (引擎+面板)
```

## 验证
```bash
curl -s http://127.0.0.1:8790/healthz                       # ok
curl -s http://127.0.0.1:8790/ | grep -E 'lang=|<title>'   # zh-CN + 中文标题
curl -s http://127.0.0.1:8790/ | grep -oE '/assets/[^"]+\.js' | head -1
# 注意: Vite 产物里中文被转义成 \uXXXX, 必须先解码再 grep, 否则误判"没汉化"
python3 - <<'EOF'
import re,urllib.request
js=urllib.request.urlopen('http://127.0.0.1:8790/assets/<上面的文件名>').read().decode()
dec=re.sub(r'\\u([0-9a-fA-F]{4})',lambda m:chr(int(m.group(1),16)),js)
print('中文字符数:',len(re.findall(r'[一-龥]',dec)))
EOF
```

## 已知残余
- 引擎（halogen-flash-server）自身上报的原始英文文本（如 flash-serve 内部日志）无法在前端汉化。
- 面板通过 `http://halogen:8731` 取数，需引擎容器 healthy 才有数据。
