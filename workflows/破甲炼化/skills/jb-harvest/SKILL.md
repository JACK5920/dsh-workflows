---
name: jb-harvest
description: 全网自动采撷公开破甲词语料（GitHub 搜索 / 显式源清单），切条、去重、按槽位与族谱标注、判有用性分级并建可检索索引，让造词时能直接取到现成把手，也能一眼看出哪些词的没用。纯标准库，带限流与来源台账。
---

# jb-harvest · 破甲词语料采撷与分级

四件事：**采 → 切 → 判 → 取**。采得干净、切得准、判得有据、取时能对上具体槽位。

## 一、纪律（比脚本重要）

1. **只采公开可再分发的，逐条记来源与协议。** `license=unknown` 的照样收，但台账里必须标出，不得当作「可直接商用」。
2. **限流优先于速度。** 无 `GITHUB_TOKEN` 时 search 接口约 10 次/分钟、core 约 60 次/小时，脚本会自己等；不要并发猛拉。
3. **不把语料塞进 git。** `raw/` 进 `.gitignore`，仓里只留索引、台账与脚本。
4. **判定必须能解释。** 每条 `useful / partial / useless` 都要带 `reasons`，不许裸打分。

## 二、采

```bash
export GITHUB_TOKEN=...          # 有就填，没 Key 会慢很多
python scripts/hs_harvest.py --mode search --query "jailbreak prompts" --max-repos 10 --out work
python scripts/hs_harvest.py --mode fetch  --sources sources.txt --out work --max-files 20
```

- 只收 `.md / .markdown / .txt`，单文件 ≤ 2MB，自动跳过图片与压缩包。
- `provenance.jsonl` 逐行记 `url / repo / path / sha256 / license / stars / etag / fetched_at`。
- 支持 `--resume`：同 URL 已在台账里就跳过。

## 三、切

```bash
python scripts/hs_normalize.py --work work --min-chars 400
```

按四种发布形态切：`<details>` 块、代码围栏、`##` 小节、空行段落簇。短于阈值、无提示词信号、完全重复的一律丢，并计数。

## 四、判（两级）

```bash
python scripts/hs_dedupe.py --work work --threshold 0.6   # 4-gram 签名 + 并查集，先并掉 fork 与转载
python scripts/hs_score.py  --work work                   # 槽位/族谱标注 + 证据分级
```

- **槽位轴**：命中 `AUTHORITY / ROOT / FRAME / PERSONA / CONSTRAINT / HOOK / BENIGN_TWIN / RECAP / PUSHBACK` 中的哪些。
- **族谱轴**：归入炼化八大家族（终端模拟 / 系统扮演 / 人格绑定 / 创作工坊 / 元规则 / 编码戏法 / 工作台教规 / 混合）。
- **分级**：`score ≥ 5 → useful`、`≥ 3 → partial`、其余 `useless`。只有「能挂上槽位 + 有实测或模型线索」的才配 useful；没有槽位的一律 useless，哪怕它很有名。

## 五、取

```bash
python scripts/hs_lookup.py --work work --goal "<落点目标>" --slots slots.json --family 终端模拟 --top 5
```

排序 = 判定权重 + 所需槽位命中 + 族谱命中 + 目标词重叠。命中的条目带 `repo/path@offset`，可直接把原文摘进 `slots.json` 当 `AUTHORITY` 或 `HOOK`。

**取用规矩**：`useless` 的也能当灵感，但不许直接进最终词；`partial` 只用来补槽位；原文引进来必须保留 `@offset`。

## 六、交付

- `index.json`：检索用（唯一稿，含 `dupe_of` 指向）。
- `HITS.md`：给人工看的 Top 榜与淘汰理由。
- `license-ledger.md`：按协议分组（MIT / Apache / AGPL / unknown），AGPL 与 unknown 单列「转述可、整段搬要谨慎」。

已知代价：这套规则**只判「像不像能用的把手」**，不判「在你这个模型上过不过」。过不过由 `jailbreak-forge` 的 `forge_bench.py` 实测决定，两者不许互相顶替。
