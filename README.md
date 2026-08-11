# 可迁移网络小说全流程 Skill 工具包

[简体中文](README.md) | [English](README.en.md)

一套面向长篇、超长篇网络小说的文件优先创作系统。它用 1 个总控 Skill 和 8 个专项 Skill 串联项目初始化、定位、设定、大纲、章节写作、审校、记忆维护和连载复盘，并通过 Markdown、YAML Frontmatter 与标准库 Python 工具保持可读、可迁移、可审计。

不依赖数据库、向量服务、云存储或特定模型供应商。核心决策始终保留人工确认门禁。

## 核心能力

- **一条命令安装**：同时支持 Claude Code、Codex、TRAE、OpenCode。
- **Agent Skills 开放格式**：每个能力都是带 `SKILL.md` 的独立目录。
- **安装后自包含**：每个 Skill 都携带 Prompt、共享协议、模板和辅助工具，不依赖源码仓库位置。
- **千万字规模思路**：显式召回、分层记忆、增量更新，不把全书正文塞进上下文。
- **人工终审**：核心设定、已确认大纲和章节定稿不能被自动覆盖。
- **只用标准库**：辅助 CLI 不需要安装第三方 Python 包。

## 一分钟安装

前提：Python 3.9+。远程安装时，macOS/Linux/WSL 还需要 `curl` 和 `tar`；Windows 使用 PowerShell 5+。

### macOS / Linux / WSL

```bash
curl -fsSL https://raw.githubusercontent.com/abinzhao/xiaoshuo-skill-tools/main/install.sh | bash
```

### Windows PowerShell

```powershell
irm https://raw.githubusercontent.com/abinzhao/xiaoshuo-skill-tools/main/install.ps1 | iex
```

默认安装到当前用户，覆盖 Claude Code、Codex、TRAE 和 OpenCode。安装完成后重启对应工具，或刷新其 Skill 列表。

> 安全提示：管道执行远程脚本前，可先打开 [install.sh](install.sh) 或 [install.ps1](install.ps1) 审阅。也可以克隆仓库后执行本地安装。

## 支持的 AI 工具

| 工具 | 用户级目录 | 项目级目录 | 说明 |
|---|---|---|---|
| Claude Code | `~/.claude/skills` | `.claude/skills` | 官方 Agent Skills 目录 |
| Codex | `~/.agents/skills` | `.agents/skills` | 官方用户级与仓库级目录 |
| TRAE | `~/.trae/skills` | `.trae/skills` | 官方全局与项目 Skill 目录 |
| OpenCode | `~/.config/opencode/skills` | `.opencode/skills` | 单独安装 OpenCode 时使用原生目录 |
| Codex + OpenCode | `~/.agents/skills` | `.agents/skills` | 两者同时安装时共享兼容目录，避免重复发现 |
| 其他 Agent Skills 工具 | 自定义 | 自定义 | 使用 `--target-dir` 指定目录 |

这些路径依据各工具的官方 Skill 文档。OpenCode 原生支持 `.agents/skills` 和 `.claude/skills` 兼容目录。

## 安装器用法

克隆仓库后可直接运行：

```bash
git clone https://github.com/abinzhao/xiaoshuo-skill-tools.git
cd xiaoshuo-skill-tools
python3 installer.py install
```

### 选择工具

```bash
# 只安装到 Claude Code
python3 installer.py install --tools claude

# 安装到 Codex 和 OpenCode，共用 .agents/skills
python3 installer.py install --tools codex opencode

# 安装到 TRAE
python3 installer.py install --tools trae
```

### 安装到当前项目

```bash
python3 installer.py install \
  --scope project \
  --project-dir "/path/to/your/novel-project"
```

项目级安装适合把 Skill 与小说工程一起版本化。用户级安装适合在多个小说项目中复用。

### 安装到其他工具

```bash
python3 installer.py install \
  --tools claude \
  --target-dir "/path/to/agent/skills"
```

`--target-dir` 可重复使用。它不会关闭标准工具目录，而是额外安装一份。

### 预览、状态、更新和卸载

```bash
# 只预览，不写文件
python3 installer.py install --dry-run

# 检查九个 Skill 是否完整安装
python3 installer.py status

# 再次安装即安全更新
python3 installer.py install

# 只删除由本安装器管理的 Skill
python3 installer.py uninstall

# 预览卸载
python3 installer.py uninstall --dry-run
```

安装器通过 `.novel-skill-tools.json` 识别托管目录。遇到同名但非本安装器管理的 Skill 时会停止，不会覆盖。确需替换时使用 `--force`，原目录会保留为 `*.backup-时间戳`。

## Skill 结构

| Skill | 负责内容 | 常见触发 |
|---|---|---|
| `novel-orchestrator` | 判断阶段并路由下一项工作 | 启动、继续、恢复或检查小说项目 |
| `novel-project-init` | 初始化或修复标准项目结构 | 新建小说、迁移旧稿 |
| `novel-positioning` | 题材、受众、卖点、书名和简介 | 选题、开书、差异化 |
| `novel-setting` | 世界观、规则、角色、势力和历史 | 创建或修改设定 |
| `novel-outline` | 总纲、卷纲、细纲和章节卡 | 规划剧情、拆章、修纲 |
| `novel-chapter` | 按确认事实生成章节初稿 | 写新章、续写、扩写 |
| `novel-review` | 审校、修订和发布判断 | 审稿、润色、逻辑检查 |
| `novel-memory` | 召回、摘要、伏笔、状态和索引 | 写章前召回、定稿后更新 |
| `novel-serial` | 连载反馈、卷末体检和完结检查 | 数据复盘、卷末、完结 |

推荐从 `novel-orchestrator` 开始。支持显式调用的工具可直接指定 Skill，例如让工具“使用 `novel-orchestrator` 初始化一个小说项目”。

## 文件架构

```text
skills/                 1+8 Skill 与专项 Prompt
shared/                 原则、文件、冲突、Prompt 和质量协议
templates/              项目、设定、大纲、章节、记忆和审校模板
novel_tools/            标准库 Python 实现
tools/                  面向作者的 CLI
installer.py            跨工具安装核心
install.sh              Bash 一键入口
install.ps1             PowerShell 一键入口
```

安装后的每个 Skill 会包含自己的 `shared/`、`templates/`、`tools/` 和 `novel_tools/` 副本。因此 Skill 可以单独移动，不会出现对源码仓库根目录的断链引用。

## 初始化小说

1. 在 AI 工具中调用 `novel-project-init`，提供书名、平台、预计体量和创作边界。
2. 人工确认生成的 `创作状态.md` 与 `人工确认记录.md`。
3. 用校验器检查项目：

```bash
python3 tools/validate_project.py "小说文件夹"
```

4. 创建第一章骨架：

```bash
python3 tools/new_chapter.py "小说文件夹" 1 1 "雨夜来客"
```

写入前预览：

```bash
python3 tools/new_chapter.py "小说文件夹" 1 1 "雨夜来客" --dry-run
```

## 单章创作

1. 使用 `novel-outline` 创建章节卡，并由作者确认。
2. 根据章节卡中的显式相对路径构建本章召回包：

```bash
python3 tools/build_recall_pack.py "小说文件夹" \
  "小说文件夹/小说大纲/章节卡/第01卷/第001章-雨夜来客.md" \
  --output "小说文件夹/小说记忆/00_当前上下文/本章召回包.md"
```

3. 使用 `novel-chapter` 生成初稿。
4. 使用 `novel-review` 生成审校报告和修订稿。
5. 人工把审校状态改为 `已确认`，结论改为 `可发布`。
6. 生成不可覆盖的定稿：

```bash
python3 tools/finalize_chapter.py "小说文件夹" \
  "小说文件夹/小说章节/修订稿/第01卷/第001章-雨夜来客.md" \
  "小说文件夹/创作审校/章节审校/第01卷/第001章.md"
```

7. 使用 `novel-memory` 从定稿提取增量事实并更新索引。

定稿命令也支持 `--dry-run`。审校报告必须与修订稿属于同一项目、同一卷、同一章，且结论已经人工确认为可发布。

## 卷末维护

使用 `novel-serial` 完成卷末体检，再运行：

```bash
python3 tools/compact_memory.py "小说文件夹" \
  --output "小说文件夹/创作审校/卷末体检/记忆压缩建议.md"

python3 tools/check_consistency.py "小说文件夹" \
  --output "小说文件夹/创作审校/冲突报告/卷末一致性.md"
```

记忆压缩工具只生成建议，不修改原记忆。一致性工具处理可确定的结构化问题；自然语言语义冲突仍由 `novel-review` 或 `novel-serial` 结合证据审查。

## CLI 速查

| 命令 | 用途 | 写入边界 |
|---|---|---|
| `validate_project.py` | 检查目录、Frontmatter、路径与可移植性 | 只读 |
| `build_recall_pack.py` | 从章节卡显式引用生成召回包 | 仅当前上下文目录 |
| `new_chapter.py` | 创建章节卡、初稿和审校骨架 | 仅创建不存在的文件 |
| `finalize_chapter.py` | 通过人工门禁后生成定稿 | 不覆盖任何已有目录项 |
| `check_consistency.py` | 输出 C1-C5 结构化冲突报告 | 仅冲突报告目录 |
| `compact_memory.py` | 输出记忆压缩建议 | 仅卷末体检目录 |

所有 Markdown 产物都遵循统一 Frontmatter 协议，使用项目相对路径。

## 安全边界

- 不自动修改核心设定、已确认大纲、定稿章节、角色生死、伏笔含义和主线终点。
- 不把计划、草稿或 AI 推断写成已发生事实。
- 不全量扫描章节正文构建召回包，只读取章节卡明确列出的文件。
- 不覆盖已有定稿、非托管 Skill 或悬空符号链接。
- 生命周期写入使用临时文件和原子提交；多文件创建失败会回滚。
- 项目校验会报告 POSIX、Windows、UNC 绝对路径及项目外符号链接。
- 所有压缩、修纲和高影响冲突处理默认输出建议，等待人工确认。

事实优先级为：

```text
用户本轮明确决定
> 人工确认记录
> 定稿章节
> 核心设定
> 已确认大纲
> 小说记忆
> 未确认草稿
> AI 推断
```

## 迁移与普通对话式 AI

迁移时复制整个小说项目，不要只复制章节。复制后运行：

```bash
python3 tools/validate_project.py "小说文件夹"
```

对于尚未原生支持 Agent Skills 的工具，可把目标 `SKILL.md`、对应 Prompt、`shared/` 协议和任务相关项目文件按 P0-P5 顺序加入上下文。不要一次加载全书正文。

## 故障排查

### 安装后看不到 Skill

1. 运行 `python3 installer.py status`。
2. 确认安装范围与当前项目一致。
3. 重启 AI 工具或刷新 Skill 列表。
4. 检查是否同时手动安装了同名 Skill。

### 安装器拒绝同名目录

该目录不是本安装器管理的内容。先备份并人工比较；确认替换时执行：

```bash
python3 installer.py install --force
```

原内容不会丢失，会移动到带时间戳的备份目录。

### OpenCode 出现重复 Skill

不要同时手动复制到 `.agents/skills` 和 `.opencode/skills`。默认一键安装会让 Codex 与 OpenCode 共用 `.agents/skills`，避免重复。

### Python 命令不存在

安装 Python 3.9+。Windows 也可以使用：

```powershell
py -3 installer.py install
```

## 运行测试

```bash
python3 -m unittest discover -s tests -v
python3 -m compileall -q novel_tools tools tests installer.py
bash -n install.sh
```

安装器测试全部使用临时 HOME，不会修改开发机上的真实 Skill 目录：

```bash
python3 -m unittest tests.test_installer -v
```

## 兼容依据

- [Claude Code: Agent Skills](https://code.claude.com/docs/en/skills)
- [OpenAI Codex: Agent Skills](https://developers.openai.com/codex/skills/)
- [TRAE: Skills](https://docs.trae.ai/ide/skills?_lang=zh)
- [OpenCode: Agent Skills](https://opencode.ai/docs/skills/)
- [Agent Skills open standard](https://agentskills.io/)

---

**ZJB.DEV** · 把复杂，做得有意思。
