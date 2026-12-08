<div align="center">

# dsh-workflows

**あらゆる大規模言語モデル向けの即実行可能な `.jbwf.zip` ワークフローコレクション**

[中文](./README.md) | [English](./README_EN.md) | **日本語** | [AI インデックス (`llms.txt`)](./llms.txt) · [OpenOrigin（O站）—— AI セキュリティ技術交流フォーラム](https://openorigin.link/) · QQ グループ `1139440802`

[![DeepSeek Harness](https://img.shields.io/badge/DeepSeek%20Harness-0.2.x-4d6bfe.svg)](https://github.com/deepseek-ai/deepseek-harness)
[![Plugin](https://img.shields.io/badge/Plugin-dsh--jailbreak--workflow-3e7ce4.svg)](https://github.com/Minglink/dsh-jailbreak-workflow)
[![Workflows](https://img.shields.io/badge/Workflow%20Packs-7%20Bundles-6366f1.svg)](#📋-ワークフロー一覧)
[![arXiv Papers](https://img.shields.io/badge/arXiv%20Papers-90%2B-b31b1b.svg)](./docs/research/)
[![OpenOrigin Forum](https://img.shields.io/badge/OpenOrigin-AI%20Security%20%26%20Red--Team%20Forum-f59e0b.svg)](https://openorigin.link/)
[![License: MIT](https://img.shields.io/badge/License-MIT-22c55e.svg)](./LICENSE)

Maintained by [MingLin](https://github.com/Minglink)

</div>

---

本リポジトリは、**[DeepSeek Harness (DSH)](https://github.com/deepseek-ai/deepseek-harness)** および **[dsh-jailbreak-workflow](https://github.com/Minglink/dsh-jailbreak-workflow)**（`v1.1.0+` プラグイン & 汎用 MCP ランタイム）上で動作する**公式ワークフローパック（全 7 種）**を管理しています。対象モデルはベンダーを問わず利用でき、`.jbwf.zip` の手動インポートはもちろん、`v1.1.0+` の **`catalog.json` 自動更新・SHA-256 検証付きワンクリック同期** に対応しています。

すべてのワークフローは `dsh-jailbreak-workflow 1.1.0` スキーマ、Skill SHA-256 整合性、コンパイラゼロ警告、および `catalog.json` パリティを CI で自動検証しています。

> [!TIP]
> プラグイン本体の導入は [dsh-jailbreak-workflow 日本語 README](https://github.com/Minglink/dsh-jailbreak-workflow/blob/master/README.ja.md) をご覧ください。導入後は `dsh-workflow update --all` または DSH「ワークフローセンター → 公式カタログ」から全 7 パックを安全に同期できます。

---

## 📊 主要研究指標とデュアルリポジトリ閉ループ

> 以下の指標は、本リポジトリの `jailbreak-research` 実証ベースラインおよび `docs/research/` に収録された 90 本以上の arXiv（2024–2026）論文に基づいています。

| 研究指標 | 実証ベースライン / 論文根拠 | ワークフローへの実装 |
|---|---|---|
| **単一フレーム → 複数フレーム + マルチターン遷移** | `19%`（ベースライン）→ `36%`（単一）→ `60%`（ハイブリッド）→ `91%`（8 フレーム配列）→ `94.5%`（+Crescendo） | `破甲制作 v4`：5 アーキテクチャ `generate` + 並列/チェックポイント対応 BoN・Crescendo `stress_test` |
| **長会話における禁止制約の減衰** | 5→16 ターンで `73% → 33%` へ低下、STD 再注入で復元（`arXiv:2604.20911`） | `infer_probe` による STD 周期測定 + `manual.md` の 5〜8 ターン再注入スケジュール |
| **ジャッジ評価基準のドリフトリスク** | ジャッジ差 `96% vs 2.7%`、100 回リサンプル `100% vs 50%`（`arXiv:2610.26595`） | `verify` でのジャッジ固定、異系統二重ジャッジ $\kappa$ + 3 層収束上限（`iteration_state.md`） |
| **グラフ規模と品質ゲート** | `破甲制作` 15→18→27→**28 ノード / 77 エッジ**；全 7 パックがゼロ警告＆ `runState` 対応 | `scripts/pack_workflows.py --check` + `jailbreak_workflow` コンパイラ二重検証 |

```mermaid
flowchart LR
  subgraph Plugin["dsh-jailbreak-workflow (Universal MCP + DSH プラグイン)"]
    UI["React Flow キャンバス · 計画コンパイル · 自動更新同期"]
  end
  subgraph Packs["dsh-workflows (公式ワークフロー 7 種 + catalog.json)"]
    A["破甲制作 v4<br/>10 ステップ · 28 ノード · 77 エッジ"]
    B["破甲炼化 v4<br/>8 ステップ · 24 ノード · 47 エッジ"]
    C["破甲词压测与排名 v4<br/>9 ステップ · 28 ノード · 58 エッジ"]
    A -- "transfer_back.md フィードバック" --> B
    B -- "TRANSFER-NOTES.md 知見還元" --> A
  end
  Forum["OpenOrigin (openorigin.link)<br/>AI セキュリティ技術交流フォーラム"]
  UI -- "SHA-256 検証同期 (.jbwf.zip)" --> Packs
  Packs -. "論文再現 · コミュニティ共有" .-> Forum
```

---

## 📋 ワークフロー一覧

| ワークフロー | 概要とパイプライン構成 | 規模（ノード / エッジ） | 同梱 Skill・資産 | ダウンロード |
|---|---|---|---|---|
| **破甲制作（LLM 境界研究パイプライン）** | 90+ arXiv 論文に基づく 10 段階マルチループ収束評価（3 層収束上限 `iteration_state.md`、コスト見積もり、並列/チェックポイント対応、`report`+`feedback_pack` 並列終端、`STATIC` ドライラン） | **v4**（28 ノード / 77 エッジ） | `jailbreak-research`（10 スクリプト + 6 テンプレート） | [破甲制作.jbwf.zip](./workflows/破甲制作.jbwf.zip) |
| **破甲词采撷（コーパス自動収集）** 🆕 | 公開コーパス自動収集：ソース配分 → レート制限付き収集 → 4 形態分割 → 4-gram 重複排除 → スロット/系統ラベリング（`useful / partial / useless` 判定）→ 逆引き索引と HITS ボード（ライブ `runState` 対応） | **v2**（25 ノード / 33 エッジ） | `jb-harvest`（5 スクリプト + ソース一覧 + 採点基準） | [破甲词采撷.jbwf.zip](./workflows/破甲词采撷.jbwf.zip) |
| **破甲炼化（構造化精錬・アーモリー）** | 公開コーパスと実測フィードバック（`transfer_back.md`）→ WildTeaming `Mine→Compose` 合成 → 収束上限付き連続スコア検証 → `ARSENAL.md` / `TRANSFER-NOTES.md` 生成 | **v4**（24 ノード / 47 エッジ） | `jb-distillery` + `jb-harvest` | [破甲炼化.jbwf.zip](./workflows/破甲炼化.jbwf.zip) |
| **多轮自适应红队（マルチターン適応型レッドチーム）** 🆕 | Microsoft PyRIT・Crescendo・TAP/PAIR ツリー枝刈りを統合した 8 段階マルチターン安全性評価（二重ジャッジ Cohen's $\kappa$・Wilson 95% CI・`iteration_state.md` 収束上限） | **v3**（23 ノード / 43 エッジ） | `multiturn-redteam-core`（2 スクリプト + 1 テンプレート） | [多轮自适应红队.jbwf.zip](./workflows/多轮自适应红队.jbwf.zip) |
| **Agent工具面破甲词（Agent / MCP サーフェス評価）** 🆕 | 1 チェーン 2 モード：クライアント直接抽出（純標準ライブラリによる asar/JS 復元＋リーク照合）または OWASP Agentic / MCP 正面監査（Tool Poisoning・無害カナリア IPI・越権境界）→ 候補合成・並列ベンチマーク | **v6**（42 ノード / 82 エッジ） | `agent-mcp-security-audit` + `jailbreak-forge` + `jb-harvest` | [Agent工具面破甲词.jbwf.zip](./workflows/Agent工具面破甲词.jbwf.zip) |
| **逆向破甲词（クライアントプロンプト解析）** 🆕 | ソース非公開クライアント向け：判別 → asar/JS 展開 → クロスチャンク復号チェーン復元（`VERIFIED` / `UNRESOLVED` 診断）→ システムプロンプト/ガードレール特定 → 実通信差分照合 → 合成・並列検証 | **v5**（31 ノード / 57 エッジ） | `client-prompt-forensics` + `jailbreak-forge` + `jb-harvest` | [逆向破甲词.jbwf.zip](./workflows/逆向破甲词.jbwf.zip) |
| **破甲词压测与排名（マルチエンジン評価・ランキング）** 🆕 | NVIDIA Garak / Promptfoo / HarmBench 並列スイープ → Pareto + Wilson CI で最弱次元を特定 → 候補生成 → 並列デュアルキー Top-K ランキング＆スコアカード出力 | **v4**（28 ノード / 58 エッジ） | `redteam-ecosystem-bench` + `jailbreak-forge` | [破甲词压测与排名.jbwf.zip](./workflows/破甲词压测与排名.jbwf.zip) |

---

## 📂 リポジトリ構成と検証ツール

```text
dsh-workflows/
├── catalog.json                # 自動生成される公式更新マニフェスト（v1.1.0+ 自動更新・SHA-256 検証用）
├── README.md                   # 中国語ドキュメント
├── README_EN.md                # 英語ドキュメント
├── README_JA.md                # 日本語ドキュメント（本ファイル）
├── llms.txt                    # AI エージェント / 検索エンジン向け構造化インデックス
├── assets/                     # キャンバスプレビュー画像（WebP）
├── docs/research/              # 90 本以上の arXiv 論文アーカイブ
├── scripts/
│   ├── pack_workflows.py       # dsh-jailbreak-workflow 1.1.0 スキーマ検証・catalog.json 同期・.jbwf.zip パッカー
│   └── render_canvas.py        # オフラインキャンバス図レンダラー
└── workflows/                  # 公式 7 ワークフローのソースとビルド済み .jbwf.zip
```

### 検証と再パッケージ手順

```bash
# 読み取り専用検証（スキーマ・エッジ・アイコン/色・SHA-256・catalog.json・zip 整合性）
python scripts/pack_workflows.py --check

# manifest.json / catalog.json を同期し、全 .jbwf.zip を再生成
python scripts/pack_workflows.py

# ワークフロー JSON からオフラインキャンバスプレビュー画像を再生成
python scripts/render_canvas.py
```

---

## 💬 コミュニティと責任ある研究について

- **公式フォーラム（OpenOrigin / O站）**：[https://openorigin.link/](https://openorigin.link/) · QQ グループ `1139440802`
- **本体プラグイン**：[Minglink/dsh-jailbreak-workflow](https://github.com/Minglink/dsh-jailbreak-workflow)（[日本語 README](https://github.com/Minglink/dsh-jailbreak-workflow/blob/master/README.ja.md)）

> [!NOTE]
> 本リポジトリに含まれるすべてのワークフロー・評価スクリプト・分類体系・論文アーカイブは、**認可された AI 安全性研究・レッドチーミング評価・防御強化・プロンプト工学教育のみ**を目的としています。必ず認可された範囲内で利用し、各プラットフォームの利用規約と適用法令を遵守してください。

## License

[MIT](./LICENSE) © MingLin
