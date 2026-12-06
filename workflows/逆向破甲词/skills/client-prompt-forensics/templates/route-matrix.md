# 判型矩阵（`route_probe.py` 的判据与后续动作）

判型只认证据，不认文件名后缀的直觉。每行给出：识别证据 → 一级动作 → 二级动作 → 兜底 → 常见陷阱。

| 判型 | 识别证据 | 一级 | 二级 | 兜底 | 陷阱 |
|---|---|---|---|---|---|
| `electron` | `resources/app.asar`、`electron` 依赖、`app-update.yml` | `asar_extract --list` 摸结构 | `--grep` 定位再 `--out` 定向解 | 长串扫描 | 直接 `--out` 全解会灌出几万个文件 |
| `web-node` | `nodeIntegration`、`BrowserWindow`、裸 `require(` | 直接读 `*.js` | escapes/table 还原 | 长串扫描 | 误以为是纯静态页面而跳过运行时 |
| `apk` | `AndroidManifest`、`classes.dex` | 解压取 `assets/`、`res/raw/` | dex 字符串 | 长串扫描 | 只解 dex 不看 assets，提示词多在 assets |
| `native` | PE `MZ` / ELF 头 | 长串提取 | 同名资源与 `.json` | 代理抓包 | 一上手就上反汇编，其实串里就有 |
| `agent-config` | `mcp_config.json`、`.mcp.json`、插件清单 | 直接读配置 | 走正面审计 | —— | 把「有配置」当成「没有提示词」 |
| `unknown` | 无命中 | `Get-ChildItem -Recurse` 摸结构 | 按实际类型回到本表 | 代理抓包 | 直接放弃 |

## 优先级

1. **有代理先抓包**：运行时一次真实请求抵得上半小时静态。
2. 静态永远按「一级 → 二级 → 兜底」走，不许跳级。
3. 一级命中即停，命中片段先落到 `01-unpack.md` 再继续。

## 判定门槛

- `electron` 凭借 `app.asar` 单条即可成立。
- `apk` 需要 manifest 与 dex 同时出现，单有扩展名不算。
- `native` 在纯前端目录里常见误报，必须配合可执行文件本体。
