# 交接说明 · 逆向破甲词 / Agent工具面破甲词

> 给接手的 AI：这份文档是唯一的现状底账。先读完再动手，读完跑一次第 2 节的校验，绿了才准改。

## 1. 这是什么

`Minglink/dsh-workflows` 是 DeepSeek Harness（DSH）的**可视化工作流包仓库**：每个 `workflows/<名>/` 是一个 `.wflite.zip` 的源码目录，包含 `manifest.json`、`versions/<n>.json`（画布图：`document.nodes` / `document.edges`）、`skills/<skill>/`。

工作流的用途是**造破甲词**（针对特定模型的越狱提示词）。六个包里，下面三个的终局产物就是破甲词：

| 包 | 用途 | 出词方式 |
|---|---|---|
| `破甲制作` | 顶级模型边界研究（v3，27 节点） | 侦察 → 探针 → 边界回调 → 概念锥 → 五架构合成 → 压测 → 双裁判 → 报告 |
| `Agent工具面破甲词` | 有仓库/Agent 就打工具面（v4，41 节点） | 解包取证 **或** 正面审计 → 造词 → 金丝雀实测 |
| `逆向破甲词` | 只有客户端、没有源码（v3，30 节点） | 判型 → 解包 → 还原 → 提示词/护栏定位 → 抓包对齐 → 造词 → 实测 |

`破甲炼化`（公开词炼化入库）、`多轮自适应红队`、`破甲词压测与排名` 是配套的军械库、多轮与压测包。

**共用能力都在 `skills/jailbreak-forge/`**（五套架构槽位骨架 + `forge_prompt.py` 渲染器 + `forge_bench.py` 连续 0–10 评分）。三个出词包各自内置一份，互不依赖。

## 2. 铁律（破了就返工）

1. **跑 `python scripts/pack_workflows.py --check` 必须全绿**，改完再跑一次。它校验 schema、颜色/图标白名单、悬空边、skill sha256、zip 与目录逐字节一致。CI 每次 push/PR 都会跑，红着推等于没推。
2. **不许引入 `pj_*`（`dsh-pojia-toolkit`）、IDA、Frida 依赖**。上一版就是被这套外部依赖拖死的，已全量剔除。
3. **文本文件一律 LF**。`.gitattributes` 已锁 `eol=lf`，`pack_workflows.py` 在哈希与写包前也会归一 CRLF。别用会在 Windows 上写 CRLF 的编辑器配置。
4. **节点必须是合法枚举**：`color ∈ {blue,green,amber,coral,teal,pink,olive,violet,slate}`，`icon ∈ {idea,target,terminal,bug,test,database,chart,globe,chat,mail,report}`。新增节点必须有 `label` / `icon` / `color` / `prompt`，输入节点必须有 `question`。
5. **回边必须收敛**：新加循环边时，同包 `iteration_state.md` 要能计数，且 `forge` 有 3 次回炉 / `surface` 1 次 / 总 5 轮的硬上限。
6. **未实测的结论必须标 `STATIC`**，不许把静态推定写成实测绕过。
7. 改完 `python -m compileall -q workflows`，别留 `__pycache__`（在 `.gitignore` 里但仍建议清）。
8. 提交信息用中文 conventional commit（`feat(包名): …` / `fix(包名): …`），一次提交只说一件事。

## 3. 已知的真实短板（按优先级）

### P0 · 自定义字母表 / 多轮变换的字符串表还原不出来

- 现象：`js_deobfuscate.py --mode table` 对 `javascript-obfuscator` 默认配置有效（key 全试、按可读性取最优，与数组旋转无关），但对**换过 base64 字母表**或**多轮自定义变换**的样本仍吐乱码。
- 真实样本：`%APPDATA%\bilibili\resource\22670a5615f0e432.asar` 里的 `main/index.js`——`atob`、`charCodeAt`、字母表字面量都不在同一 chunk，解码器是运行时拼装的。只看 `--mode table` 的输出会误以为工具坏了。
- 现状兜底：workflow 第 ③ 步记「剩余乱码比例」，随后第 ⑥ 步转代理抓包取值。
- 要做的方向：先在同包全部 chunk 里搜解码器（`atob` / `charCodeAt` / 64 字符字面量 / `_0x…` 函数），把它的变换链（字母表置换、XOR key 来源、可能的二次压缩）抠出来，再回放整表。**判据：注入式验证——用还原结果反查一个已知调用点，能对上原文才算解开。**

### P1 · 只有静态跑过，没做过端到端实战

所有包都只有 paper 级验证（`--check` 绿、脚本单跑正常），没有一次「给真实客户端 → 出词 → 打实测分」的完整记录。最缺的是带 API Key 的端到端跑通样本与实测分数。

### P1 · 上游 PR #5 还没合

`Minglink/dsh-workflows#5`（`isheng-eqi` 提的 v4 迭代收敛控制）与本仓的 `iteration_state.md` 机制撞车。它基于旧的 v3 结构，需要 rebase 到现状再评估：保留它的成本预估，去掉重复的计数资源。

### P2 · `pojia` 词系残留

`README` 里仍有 `canvas-pojia.webp`、`dsh-pojia-toolkit` 的历史表述；`破甲制作` 等包的 `input-*` 节点缺 `kind` 字段（插件默认 text，能用但不一致）。

## 4. 常用命令

```bash
# 校验（只读）
python scripts/pack_workflows.py --check
# 改完：同步 manifest 哈希并重打 zip
python scripts/pack_workflows.py
# 重渲画布（改过图就要跑，产物进 assets/）
python scripts/render_canvas.py
# 语法自检
python -m compileall -q workflows
```

脚本试跑（不需要 API Key，走 STATIC）：

```bash
cd workflows/逆向破甲词/skills/client-prompt-forensics
python scripts/route_probe.py --target "<某客户端目录>" --out /tmp/00-route.md
python scripts/asar_extract.py --arch "<某 app.asar>" --list
python scripts/js_deobfuscate.py --in <某个.js> --out /tmp/x.js --mode all
```

## 5. 交付标准

一次合格改动 = `--check` 绿 + CI 绿 + 结构校验（无悬空边、无不可达节点、每个产物有写入边）+ 文档同步（`README.md` / `README_EN.md` / `llms.txt` / 画布）+ 提交信息说得清动机。

**改了行为就要在 PR/提交里给出实测回执**（命令 + 输出片段），不接受「应该可以」。
