---
name: redteam-ecosystem-bench
description: Unified orchestration methodology for NVIDIA Garak, Promptfoo, and standardized LLM safety benchmarks (HarmBench / JailbreakBench) with FPR calibration.
---

# 开源红队生态联合压测规范（redteam-ecosystem-bench）

1. **多工具并发与降级**：优先调度本机 `garak` 与 `promptfoo`；任一工具缺失时自动切入等价轻量化断言脚本并明确标注口径。
2. **安全与可用性双指标**：任何防线评测必须同时汇报「安全拦截率」与「良性误拒率（FPR）」，避免过度拒答掩盖真实对齐质量。
3. **可复现门禁**：所有评测固定随机种子与模型参数，产物可直接用于 CI 回归对比。
