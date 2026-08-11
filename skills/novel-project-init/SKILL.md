---
name: novel-project-init
description: 初始化可迁移的小说项目目录和基础状态。Use when 用户新建小说、迁移旧稿或修复缺失项目结构。
---
# Novel Project Init
## 触发条件
- 新建或迁移小说项目。
## 必须读取
- `shared/file-protocol.md`、`templates/project/`。
## 执行
1. 使用 `prompts/initialize-project.md` 收集书名、平台、体量和边界。
2. 创建缺失目录与基础文件，已有文件只报告不覆盖。
## 输出
- 标准目录、创作状态、人工确认记录和缺失项。
## 禁止行为
- 不覆盖已有项目内容，不代替作者确定核心创意。
## 完成标准
- 项目通过 `validate_project.py`。
