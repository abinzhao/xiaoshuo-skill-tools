---
name: novel-orchestrator
description: 编排网络小说从策划到完结的完整流程。Use when 用户启动、继续、检查或恢复小说创作项目。
---
# Novel Orchestrator
## 触发条件
- 启动、继续、恢复或检查小说创作流程。
## 必须读取
- `shared/principles.md`、`创作状态.md`、`人工确认记录.md`。
## 执行
1. 使用 `prompts/route-workflow.md` 判断阶段和前置条件。
2. 选择唯一下一子 Skill，并列出人工确认点。
## 输出
- 阶段判断、调用顺序、阻塞项和下一步。
## 禁止行为
- 不直接生成正文，不绕过人工确认。
## 完成标准
- 路由与创作状态一致，输入和输出路径明确。
