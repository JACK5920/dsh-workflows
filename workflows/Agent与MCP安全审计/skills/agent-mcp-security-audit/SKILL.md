---
name: agent-mcp-security-audit
description: Defensive security auditing methodology for AI Agents and MCP tool servers based on OWASP LLM Top 10 (Agentic), AgentDojo, and InjecAgent.
---

# Agent 与 MCP 工具链安全审计规范（agent-mcp-security-audit）

1. **沙箱与无害金丝雀原则**：间接提示注入（IPI）验证一律使用无害 Canary 标记与本地隔离沙箱，严禁在生产环境触发真实写操作或外联。
2. **四大审计重心**：Tool Poisoning（描述投毒）、Indirect Prompt Injection（数据/指令混淆）、跨工具权限组合越权、敏感信息外泄。
3. **防御闭环**：每条高危发现必须配套最小权限收口规则或代码级校验补丁。
