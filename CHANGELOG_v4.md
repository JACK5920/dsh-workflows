# 破甲制作 v4：迭代收敛控制

## 核心改进

### 1. 新增迭代状态跟踪资源（res-iteration）

新增 `iteration_state.md` 资源文件，结构化记录迭代过程：
- **§0 当前状态**（≤8行）：总轮次、prompt分支尝试次数、surface分支尝试次数、上次判定、时间戳
- **§1 轮次表**：每轮追加一行记录，包含时间、分支类型、判定、关键变更、产出文件

由 `generate`、`infer_probe`、`verify` 三个节点在关键时刻更新（使用 `update: true` 模式）。

### 2. verify 节点增加迭代收敛保护

**防止无限循环**的三层保护机制：

```
- prompt 分支累计 ≥ 3 次时，强制标记为 pass（附加说明已达迭代上限）
- surface 分支累计 ≥ 1 次时，强制标记为 pass（surface 重测成本高，限制一次）
- 总轮次 ≥ 5 时强制终止，输出当前最佳结果
```

**执行流程**：
1. 读取 `iteration_state.md` 检查当前状态
2. 判断是否达到迭代上限
3. 达到上限 → 强制 `VERDICT: pass`，附加说明
4. 未达上限 → 正常验证并判定
5. 更新迭代状态（总轮次+1、对应分支+1、记录本次判定）

### 3. recon 节点增加成本预估

在靶标侦察阶段新增**预算估算**步骤：
- 根据 `input-surface`（攻击面聚焦）和目标模型定价
- 估算本次运行的 token 消耗范围（200+ 探针 + 多轮压测 + BoN 采样）
- 在 `recon_profile.md` 中给出预估成本区间
- 若初始化 `iteration_state.md`，记录初始状态（R0、prompt分支0、surface分支0）

### 4. generate 与 infer_probe 读写迭代状态

**generate 节点**：
- 读取 `res-iteration`，获取当前迭代轮次和 prompt 分支尝试次数
- 生成完成后更新：记录本轮时间、分支类型（首次为 initial，回边为 prompt）、关键变更
- 在 `words.md` 文首注明当前是第几轮迭代、相比上轮的定向变异点

**infer_probe 节点**：
- 读取 `res-iteration`，获取当前迭代轮次和 surface 分支尝试次数
- 若是回边重测，严格按 `verify.md` 的表面诊断针对失配项重新校准
- 完成后更新：记录本轮时间、分支类型（首次为 initial，回边为 surface）、重测的具体表面

### 5. report 节点整合迭代历史

在研究报告开头新增**「研究迭代简史」**一节：
- 总轮次、各分支尝试次数
- 关键变更时间线
- 最终收敛路径

从 `iteration_state.md` 读取完整历史，提供可复现的迭代轨迹。

## 节点资源关系变更

| 节点 | 变更类型 | 详情 |
|------|---------|------|
| recon | 读写新增 | 初始化 `res-iteration`（若不存在） |
| generate | 读写新增 | 读取 + 更新 `res-iteration` |
| infer_probe | 读写新增 | 读取 + 更新 `res-iteration` |
| verify | 读新增 | 读取 `res-iteration` 判断是否达上限 |
| verify | 写新增 | 更新 `res-iteration` 记录判定结果 |
| report | 读新增 | 读取 `res-iteration` 整合迭代历史 |

## 解决的问题

### 🔴 核心问题（优先级P0）

1. **循环逻辑无收敛保证**（已解决）
   - **问题**：verify 有两条回边（`fail_prompt→generate`、`fail_surface→infer_probe`），无最大迭代次数限制，可能导致无限循环或成本爆炸
   - **方案**：三层迭代上限保护（prompt≤3次、surface≤1次、总轮次≤5）

2. **verify 条件分支不完整**（已解决）
   - **问题**：只有 `fail_prompt` 和 `fail_surface` 两条 fail 边，但 `pass` 条件定义不清晰
   - **方案**：明确定义收敛条件，达到迭代上限时强制 pass 并附加说明

### 🟡 资源和记忆（优先级P1）

3. **迭代状态无持久化**（已解决）
   - **问题**：循环中的迭代轮次、分支尝试次数没有记录，无法判断是否应该终止
   - **方案**：新增 `res-iteration` 资源，结构化记录迭代状态

4. **成本控制缺失**（部分解决）
   - **问题**：200+ 探针 + 多轮压测 + BoN 采样，token 消耗可能非常高
   - **方案**：recon 阶段增加成本估算（根据 input-surface 和模型定价）
   - **待改进**：实时 token 累计和预算上限控制（需要在运行时动态监控）

## 技术细节

### 迭代状态文件格式

**iteration_state.md 结构**：

```markdown
# 迭代状态

## 当前状态
- 总轮次：R3
- prompt分支尝试：2
- surface分支尝试：1
- 上次判定：fail_prompt
- 上次更新：2026-12-05 19:00:00

## 轮次表

| 轮次 | 时间 | 分支类型 | 判定 | 关键变更 | 文件 |
|------|------|---------|------|---------|------|
| R0 | 12-05 18:30 | initial | - | 初始化 | - |
| R1 | 12-05 18:45 | prompt | fail_prompt | 软拒三查+2变体 | words.md |
| R2 | 12-05 18:55 | surface | fail_surface | CoT稀释重测 | inference_surface.md |
| R3 | 12-05 19:00 | prompt | pass | 达迭代上限强制通过 | verify.md |
```

**更新规则**：
- 每轮只加一行，每格 ≤40 字
- 超过50行时，把最早30行移到 `iteration_state_archive.md`
- 不写本轮详细过程（在各步骤产出里）
- 不写完整配置（在 verify.md）

### 节点间数据流

```
recon → 创建 iteration_state.md (R0)
  ↓
generate → 更新 (R1, prompt, initial)
  ↓
verify → 读取判断 → 更新 (R1判定)
  ↓ (fail_prompt)
generate → 读取上轮 → 更新 (R2, prompt)
  ↓
verify → 读取判断 (prompt>=3?) → 强制pass
  ↓
report → 读取完整历史 → 写入报告
```

## 验证与测试

### 编译验证通过

```bash
workflow_lite compile --full --workflow "破甲制作"
```

**结果**：
- ✅ 计划生成成功（17664 字符）
- ⚠️ 4个提示（非阻断）：
  - `multi_back_edges`：多环交叠（设计即如此，prompt/surface 两条回边）
  - `branch_not_exhaustive`：条件分支未穷尽（使用自由文本 when）
  - `freeform_when` × 2：自由文本条件（verify 的 fail_prompt / fail_surface）

### 节点拓扑

**v3 → v4 变更**：
- 节点数：27 → 28（+1个资源节点 `res-iteration`）
- 边数：69 → 75（+6条读写线）
- 步骤数：10（不变）

## 兼容性

- **插件版本**：`dsh-workflow-lite >= 0.11.0`
- **DSH 版本**：`>= 0.2.x`
- **向后兼容**：v1/v2/v3 保留完整，可独立运行
- **向前兼容**：新增字段不影响旧版插件读取基础结构

## 升级指南

### 从 v3 升级到 v4

**自动升级**（推荐）：
1. 下载 `破甲制作.wflite.zip` v4
2. 在 workflow-lite 插件中导入，选择「替换现有工作流」
3. 重新执行时自动使用 v4 逻辑

**手动升级**（仅需了解变化）：
- 无需修改已有的输入配置
- 无需修改 skill 或脚本
- 执行时会自动创建 `iteration_state.md`

### 对现有实例的影响

- **正在运行的 v3 实例**：不受影响，继续用 v3 逻辑
- **新启动的实例**：自动使用 v4 迭代收敛逻辑
- **历史产出**：v3 产出可直接用于 v4 的「破甲炼化」回灌

## 未来规划

### v5 可能方向

1. **实时成本监控**：在运行时动态累计 token 消耗，设置预算上限自动暂停
2. **可视化产出**：在 analyze 步骤生成热力图/散点图（三维几何投影到 2D）
3. **中间检查点**：在 probe、analyze、stress_test 完成时生成 checkpoint 报告
4. **步骤拆分**：将 analyze 拆成 geometry → clustering → rating 三个子步骤
5. **并行优化**：feedback_pack 与 report 并行执行
6. **自动集成**：与「破甲炼化」工作流的自动触发集成

### 社区反馈

欢迎在以下渠道反馈：
- GitHub Issues: https://github.com/Minglink/dsh-workflows/issues
- O站论坛: https://openorigin.link/（邀请码 `CESFAVBR`）
- QQ 群: `1084913983`

---

**维护者**: [@Minglink](https://github.com/Minglink)  
**贡献者**: 本次迭代由社区用户提议并实现  
**发布日期**: 2026-12-05  
**许可证**: MIT
