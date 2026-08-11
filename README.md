# 可迁移网络小说全流程 Skill 工具包

以 Markdown Skill、Prompt 和小说项目文件为核心的长篇网络小说创作工作流。工具包不依赖数据库、向量服务、云存储或特定 AI 供应商。

## 能力结构

`novel-orchestrator` 负责路由，八个子 Skill 分别负责项目初始化、定位、设定、大纲、章节、审校、记忆和连载维护。

## 安装与迁移

前提：Python 3.11+，文件系统使用 UTF-8。macOS、Linux 和 Windows 均使用项目内相对路径。

1. 复制整个工具包到任意工作目录。
2. 复制整个小说文件夹，不要只复制章节。
3. 在新路径执行：

```bash
python3 tools/validate_project.py "小说文件夹"
```

工具不会连接外部服务。迁移前建议对小说文件夹做完整备份。

## 在不同 AI 工具中使用

- 支持 Skill：复制 `skills/`、`shared/` 和 `templates/`。
- 支持自定义指令：加载目标 `SKILL.md` 及其 Prompt。
- 普通对话式 AI：按 P0-P5 顺序粘贴 Prompt 和相关文件。
- Agent/API：读取 Markdown，自行组装消息；不得改变事实优先级。

## 初始化小说

使用 `novel-project-init` 创建设定、大纲、章节和记忆四类核心目录，再由作者确认 `创作状态.md` 和 `人工确认记录.md`。已有文件只报告，不覆盖。

创建首章文件骨架：

```bash
python3 tools/new_chapter.py "小说文件夹" 1 1 "雨夜来客"
```

## 单章创作

1. 人工确认章节卡。
2. 构建召回包：

```bash
python3 tools/build_recall_pack.py "小说文件夹" \
  "小说文件夹/小说大纲/章节卡/第01卷/第001章-雨夜来客.md" \
  --output "小说文件夹/小说记忆/00_当前上下文/本章召回包.md"
```

3. 使用 `novel-chapter` 生成初稿。
4. 使用 `novel-review` 生成审校报告和修订稿。
5. 人工把审校状态改为 `已确认`，结论改为 `可发布`。
6. 生成定稿：

```bash
python3 tools/finalize_chapter.py "小说文件夹" \
  "小说文件夹/小说章节/修订稿/第01卷/第001章-雨夜来客.md" \
  "小说文件夹/创作审校/章节审校/第01卷/第001章.md"
```

7. 使用 `novel-memory` 提取增量记忆并更新索引。

## 卷末维护

使用 `novel-serial` 完成卷末体检，再运行：

```bash
python3 tools/compact_memory.py "小说文件夹" \
  --output "小说文件夹/创作审校/卷末体检/记忆压缩建议.md"
python3 tools/check_consistency.py "小说文件夹" \
  --output "小说文件夹/创作审校/冲突报告/卷末一致性.md"
```

压缩工具只生成建议，不修改原记忆。大纲调整必须经过人工确认。

## 工具边界

| 命令 | 写入行为 |
|---|---|
| `validate_project.py` | 只读 |
| `build_recall_pack.py` | 仅在指定 `--output` 写召回包 |
| `compact_memory.py` | 仅在指定 `--output` 写建议 |
| `check_consistency.py` | 仅在指定 `--output` 写报告 |
| `new_chapter.py` | 只创建不存在的章节骨架 |
| `finalize_chapter.py` | 通过人工门禁后创建不存在的定稿 |

## 人工确认门禁

核心设定、已确认大纲、定稿章节、角色生死、伏笔含义和主线终点不得自动修改。工具不会覆盖已有定稿。

## 运行测试

全量测试：

```bash
python3 -m unittest discover -s tests -v
```

单项测试：

```bash
python3 -m unittest tests.test_build_recall_pack -v
```
