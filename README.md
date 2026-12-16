# Agent Stuff

可复用的 agent skills 集合，当前包含适用于 Codex 工作流的六个 skill：

- `commit`：创建简洁、规范的 Conventional Commits 提交。
- `github-weekly-summary`：先发现近期参与仓库，再逐分支查询过去 7 天的 GitHub 提交，按项目简洁总结工作成果。
- `compare-models`：通过 Artificial Analysis 比较模型价格、能力指数与任务成本。
- `video-frame-overview`：为本地或 SSH 远程视频生成带时间戳的抽帧总览图。
- `select-design`：结合项目代码对比设计规范，预览入围方案，确认后生成项目专属的 `DESIGN.md`。
- [`first-principles`](skills/first-principles/SKILL.md)：先判断需求是否值得做。能删就说明理由并结束，否则从事实与硬约束推导最简方案。

优先使用 `$first-principles` 显式调用；`/first-principles` 只是文本提示，客户端不保证将其识别为原生命令。自然语言触发取决于 Skill 描述是否对模型可见。在已测的 Codex CLI `0.178.0-alpha.5` 中，默认隐藏 Skill 描述，隐式请求可能无法加载 Skill；仅在当前调用中显示描述可执行：

```bash
codex exec --disable omit_skill_descriptions '$first-principles 我们需要 Redis 吗？'
```

该选项对本次调用中的全部 Skill 生效，会增加技能目录的上下文开销；其他客户端或版本的默认行为需另行确认。

也可以直接询问需求是否必要，例如：

> 我们每天只同步一次数据，现有定时任务能按时完成。还有必要单独建一个同步服务吗？

## 查看可用 skill

以下本地命令均在仓库根目录执行。

```bash
npx -y skills add . --list
```

## 本地维护：推荐软链接

让仓库中的 `skills/<name>` 作为唯一源文件，在用户级目录 `~/.agents/skills/<name>` 建立软链接。修改本地文件或拉取仓库更新后，无需重新安装。Codex 官方支持该目录及软链接，并自动检测 skill 变化；未识别更新时重启 Codex。参见 [官方说明](https://learn.chatgpt.com/docs/build-skills)。

需要 Python 3。先预览，再执行所需安装命令：

```bash
# 只预览，不修改安装目录
python3 scripts/link_skills.py github-weekly-summary --dry-run

# 安装单个或多个 skill
python3 scripts/link_skills.py github-weekly-summary
python3 scripts/link_skills.py commit compare-models

# 需要全部 skill 时，显式选择 --all
python3 scripts/link_skills.py --all --dry-run
python3 scripts/link_skills.py --all
```

脚本自动定位仓库，无需写死 macOS 或 Linux 路径。同一个链接重复执行会显示 `UNCHANGED`；若发现同名文件、目录、不同目标链接或失效链接，会在创建任何链接前停止，不覆盖已有内容。`--dry-run` 也不会创建目录。用 `--target /path/to/project/.agents/skills` 可以改为项目级安装。

更新和移除：

```bash
# 获取远端更新；软链接本身不会自动拉取代码
git pull --ff-only

# 移除某个安装链接，保留仓库中的源文件
unlink "$HOME/.agents/skills/github-weekly-summary"
```

仓库路径需要保持稳定；移动仓库后应重新建立链接。新增 skill 也需要单独链接，或再次执行 `--all`。同一个 skill 只保留一处安装，避免与旧的 `~/.codex/skills` 或其他目录中的同名副本重复；本脚本不会自动迁移或删除旧安装。

## 使用 skills CLI 安装

不直接维护源文件时，也可使用 `skills` CLI。此方式与上面的仓库软链接方案择一使用；本仓库脚本提供的是直接指向当前 checkout 的链接。

安装单个 skill：

```bash
npx -y skills add . --skill commit
```

一次安装多个 skill：

```bash
npx -y skills add . \
  --skill commit github-weekly-summary compare-models video-frame-overview select-design first-principles
```

添加 `-g` 可以安装到用户级目录：

```bash
npx -y skills add . --skill commit -g
```

## GitHub 安装

从 GitHub 安装只包含远端已推送的内容，不包含本地未发布的修改。安装单个 skill：

```bash
npx -y skills add https://github.com/dwssef/agent-stuff.git --skill commit
```

或者一次安装全部 skill：

```bash
npx -y skills add https://github.com/dwssef/agent-stuff.git \
  --skill commit github-weekly-summary compare-models video-frame-overview select-design first-principles
```

只安装给 Codex 使用：

```bash
npx -y skills add https://github.com/dwssef/agent-stuff.git \
  --skill compare-models \
  --agent codex \
  --yes
```

如需安装到 Codex 的用户级目录，可额外添加 `--global`：

```bash
npx -y skills add https://github.com/dwssef/agent-stuff.git \
  --skill compare-models \
  --agent codex \
  --global \
  --yes
```

也可以用 `owner/repo` 简写，并重复 `--skill` 指定多个 skill：

```bash
npx -y skills@latest add dwssef/agent-stuff --skill commit --skill compare-models
```

## 更新

更新已安装的 skill 到最新版本：

```bash
npx -y skills@latest update commit compare-models
```

只更新全局安装的 skill，在命令末尾加 `-g`：

```bash
npx -y skills@latest update commit compare-models -g
```

只更新当前项目下的 skill，可加 `-p`：

```bash
npx -y skills@latest update commit compare-models -p
```

## 开发约定

每个 skill 位于 `skills/<skill-name>/`，入口文件必须是 `SKILL.md`。脚本、测试和 agent 元数据应与对应的 skill 一起维护。

软链接脚本的验证：`python3 -m unittest discover -s tests -v`。测试使用隔离临时目录，不写入真实安装目录。
