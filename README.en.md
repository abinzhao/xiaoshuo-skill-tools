# Portable End-to-End Web Novel Skill Toolkit

[简体中文](README.md) | [English](README.en.md)

A file-first writing system for long and ultra-long web novels. One orchestrator Skill and eight specialist Skills cover project setup, positioning, worldbuilding, outlining, chapter drafting, review, memory maintenance, and serialization analysis.

The toolkit uses Markdown, YAML Frontmatter, and Python standard-library tools. It requires no database, vector service, cloud storage, or model-specific API. High-impact creative decisions always remain behind a human approval gate.

## Highlights

- **One-command install** for Claude Code, Codex, TRAE, and OpenCode.
- **Open Agent Skills format** with one `SKILL.md` directory per capability.
- **Self-contained bundles** containing prompts, shared protocols, templates, and CLI tools.
- **Long-form memory model** based on explicit recall, layered summaries, and incremental updates.
- **Human final review** for core settings, approved outlines, and final chapters.
- **No third-party Python packages** for the authoring CLI.

## One-command install

Requirements: Python 3.9+. Remote installation on macOS/Linux/WSL also needs `curl` and `tar`; Windows needs PowerShell 5+.

### macOS / Linux / WSL

```bash
curl -fsSL https://raw.githubusercontent.com/abinzhao/xiaoshuo-skill-tools/main/install.sh | bash
```

### Windows PowerShell

```powershell
irm https://raw.githubusercontent.com/abinzhao/xiaoshuo-skill-tools/main/install.ps1 | iex
```

The default command installs all nine Skills at user scope for Claude Code, Codex, TRAE, and OpenCode. Restart the relevant tool or refresh its Skill list after installation.

> Security note: review [install.sh](install.sh) or [install.ps1](install.ps1) before piping remote code into a shell. You can also clone the repository and run the installer locally.

## Supported AI tools

| Tool | User scope | Project scope | Notes |
|---|---|---|---|
| Claude Code | `~/.claude/skills` | `.claude/skills` | Official Agent Skills locations |
| Codex | `~/.agents/skills` | `.agents/skills` | Official user and repository locations |
| TRAE | `~/.trae/skills` | `.trae/skills` | Official global and project locations |
| OpenCode | `~/.config/opencode/skills` | `.opencode/skills` | Native paths when installed alone |
| Codex + OpenCode | `~/.agents/skills` | `.agents/skills` | Shared compatible path prevents duplicate discovery |
| Other Agent Skills tools | Custom | Custom | Use `--target-dir` |

OpenCode officially discovers compatible `.agents/skills` and `.claude/skills` locations in addition to its native directory.

## Installer reference

Clone and install locally:

```bash
git clone https://github.com/abinzhao/xiaoshuo-skill-tools.git
cd xiaoshuo-skill-tools
python3 installer.py install
```

### Select tools

```bash
# Claude Code only
python3 installer.py install --tools claude

# Codex and OpenCode through one shared .agents/skills installation
python3 installer.py install --tools codex opencode

# TRAE only
python3 installer.py install --tools trae
```

### Install into a project

```bash
python3 installer.py install \
  --scope project \
  --project-dir "/path/to/your/novel-project"
```

Use project scope when the writing workflow should be versioned with one novel. Use user scope when the Skills should be available across many projects.

### Install into another compatible tool

```bash
python3 installer.py install \
  --tools claude \
  --target-dir "/path/to/agent/skills"
```

`--target-dir` is repeatable and adds custom destinations without disabling the selected standard tool destinations.

### Preview, inspect, update, and uninstall

```bash
# Preview without writing
python3 installer.py install --dry-run

# Check all nine managed Skills
python3 installer.py status

# Re-running install performs a managed update
python3 installer.py install

# Remove only Skills owned by this installer
python3 installer.py uninstall

# Preview removal
python3 installer.py uninstall --dry-run
```

Managed bundles contain `.novel-skill-tools.json`. The installer refuses to replace same-name directories it does not own. `--force` preserves each unmanaged directory as a timestamped backup before installing.

## Skill catalog

| Skill | Responsibility | Typical trigger |
|---|---|---|
| `novel-orchestrator` | Determine project phase and route the next task | Start, continue, recover, or inspect a novel |
| `novel-project-init` | Create or repair the portable project structure | New novel or legacy manuscript migration |
| `novel-positioning` | Genre, audience, selling points, title, and synopsis | Concept selection and differentiation |
| `novel-setting` | World rules, characters, factions, places, and history | Create or change story settings |
| `novel-outline` | Master outline, volume outline, scene outline, chapter cards | Plot planning and restructuring |
| `novel-chapter` | Draft a chapter from approved facts | Draft, continue, or expand prose |
| `novel-review` | Review, revise, and produce a release recommendation | Editing, polishing, and logic review |
| `novel-memory` | Recall packs, summaries, clues, state, and indexes | Pre-draft recall and post-final updates |
| `novel-serial` | Reader feedback, volume audits, and ending checks | Serialization review and completion |

Start with `novel-orchestrator`. In tools that support explicit invocation, ask the agent to use that Skill for the current novel project.

## Repository layout

```text
skills/                 1+8 Skills and task prompts
shared/                 principles, file, conflict, prompt, and quality protocols
templates/              project, setting, outline, chapter, memory, and review templates
novel_tools/            Python standard-library implementation
tools/                  author-facing CLI commands
installer.py            cross-tool installation core
install.sh              Bash bootstrap
install.ps1             PowerShell bootstrap
```

Every installed Skill receives its own copies of `shared/`, `templates/`, `tools/`, and `novel_tools/`. Moving an installed Skill therefore does not break references back to the source repository.

## Create a novel project

1. Invoke `novel-project-init` and provide title, platform, target length, and creative boundaries.
2. Review and approve `创作状态.md` and `人工确认记录.md`.
3. Validate the generated project:

```bash
python3 tools/validate_project.py "novel-directory"
```

4. Create the first chapter skeleton:

```bash
python3 tools/new_chapter.py "novel-directory" 1 1 "The Visitor in the Rain"
```

Preview the write operation first:

```bash
python3 tools/new_chapter.py "novel-directory" 1 1 "The Visitor in the Rain" --dry-run
```

The current templates and metadata labels are Chinese because the toolkit targets Chinese web-fiction workflows. The file protocol remains plain UTF-8 Markdown and is model-independent.

## Chapter workflow

1. Use `novel-outline` to create a chapter card and approve it manually.
2. Build a recall pack from explicit project-relative references:

```bash
python3 tools/build_recall_pack.py "novel-directory" \
  "novel-directory/小说大纲/章节卡/第01卷/第001章-雨夜来客.md" \
  --output "novel-directory/小说记忆/00_当前上下文/本章召回包.md"
```

3. Use `novel-chapter` to generate a draft.
4. Use `novel-review` to create a review report and revision.
5. Set the review status to `已确认` and conclusion to `可发布` after human review.
6. Create the immutable final chapter:

```bash
python3 tools/finalize_chapter.py "novel-directory" \
  "novel-directory/小说章节/修订稿/第01卷/第001章-雨夜来客.md" \
  "novel-directory/创作审校/章节审校/第01卷/第001章.md"
```

7. Use `novel-memory` to extract incremental facts from the final chapter.

Finalization also supports `--dry-run`. The review and revision must belong to the same project, volume, and chapter, and the review must be explicitly approved for release.

## End-of-volume maintenance

Use `novel-serial` for the volume audit, then run:

```bash
python3 tools/compact_memory.py "novel-directory" \
  --output "novel-directory/创作审校/卷末体检/记忆压缩建议.md"

python3 tools/check_consistency.py "novel-directory" \
  --output "novel-directory/创作审校/冲突报告/卷末一致性.md"
```

Compaction produces recommendations without changing source memory. The consistency checker handles deterministic structured conflicts; semantic natural-language conflicts remain evidence-based review tasks for `novel-review` or `novel-serial`.

## CLI reference

| Command | Purpose | Write boundary |
|---|---|---|
| `validate_project.py` | Validate structure, Frontmatter, paths, and portability | Read-only |
| `build_recall_pack.py` | Build recall from explicit chapter-card references | Current-context directory only |
| `new_chapter.py` | Create chapter-card, draft, and review skeletons | New files only |
| `finalize_chapter.py` | Create a final chapter after human approval | Never overwrites an existing entry |
| `check_consistency.py` | Generate a structured C1-C5 conflict report | Conflict-report directory only |
| `compact_memory.py` | Generate memory compaction advice | Volume-audit directory only |

All generated Markdown follows the shared Frontmatter protocol and uses project-relative references.

## Safety boundaries

- Never auto-edit core settings, approved outlines, final chapters, character deaths, clue meanings, or the main ending.
- Never promote a plan, draft, or model inference into an established fact.
- Recall reads only files explicitly named by the approved chapter card.
- Existing finals, unmanaged Skills, and dangling symbolic links are not overwritten.
- Lifecycle writes use temporary files and atomic publication; failed multi-file creation rolls back.
- Portability checks detect POSIX, Windows, and UNC absolute paths plus external symbolic links.
- Compaction, outline changes, and high-impact conflict handling remain recommendations until approved.

Fact precedence:

```text
Explicit decision in the current user turn
> human approval record
> final chapter
> core setting
> approved outline
> novel memory
> unapproved draft
> AI inference
```

## Migration and non-Skill tools

Copy the complete novel directory, not only chapter files. Validate it after moving:

```bash
python3 tools/validate_project.py "novel-directory"
```

For conversational tools without native Agent Skills support, provide the selected `SKILL.md`, its prompt, shared protocols, and task-relevant project files in P0-P5 order. Do not load the entire manuscript.

## Troubleshooting

### Skills do not appear

1. Run `python3 installer.py status`.
2. Confirm that user or project scope matches where the tool is running.
3. Restart the tool or refresh Skill discovery.
4. Check for manually installed duplicate names.

### The installer refuses an existing directory

The directory is not managed by this installer. Back it up and compare it first. To preserve it as a timestamped backup and continue:

```bash
python3 installer.py install --force
```

### OpenCode shows duplicate Skills

Do not manually install the same bundle into both `.agents/skills` and `.opencode/skills`. The default all-tool installation shares `.agents/skills` between Codex and OpenCode.

### Python is not found on Windows

Install Python 3.9+ or use the Python launcher:

```powershell
py -3 installer.py install
```

## Tests

```bash
python3 -m unittest discover -s tests -v
python3 -m compileall -q novel_tools tools tests installer.py
bash -n install.sh
```

Installer tests use temporary home directories and never modify real user Skill locations:

```bash
python3 -m unittest tests.test_installer -v
```

## Compatibility references

- [Claude Code: Agent Skills](https://code.claude.com/docs/en/skills)
- [OpenAI Codex: Agent Skills](https://developers.openai.com/codex/skills/)
- [TRAE: Skills](https://docs.trae.ai/ide/skills?_lang=en)
- [OpenCode: Agent Skills](https://opencode.ai/docs/skills/)
- [Agent Skills open standard](https://agentskills.io/)

---

**ZJB.DEV** · Making complexity interesting.
