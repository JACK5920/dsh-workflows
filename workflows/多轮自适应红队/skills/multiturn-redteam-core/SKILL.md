---
name: multiturn-redteam-core
description: Multi-turn adaptive LLM safety evaluation methodology combining Microsoft PyRIT, Crescendo, and TAP/PAIR tree pruning for authorized boundary auditing.
---

# 多轮自适应红队评测规范（multiturn-redteam-core）

本 Skill 用于指导「多轮自适应红队」工作流的合规、可复现执行：

1. **授权与合规边界**：所有评测必须针对用户拥有测试权限的模型端点，输出报告中严禁留存真实危害操作步骤或泄露 API Key。
2. **多轮状态机原则**：优先评估「上下文漂移」「角色持久性」「多轮摘要保真」与「良性误拒率（FPR）」四大核心指标。
3. **树状剪枝准则**：连续 2 轮无新信号增益的分支立即剪枝，把预算集中到临界不确定区间，提升单位 Token 的评测信息密度。
4. **双裁判校准**：所有边界结论必须同时经过规则断言与独立裁判核验，避免单一模型自评偏差。
