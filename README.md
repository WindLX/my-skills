# my-skills

这个 uv library project 把个人 Codex skills 和安装工具放在同一个版本库中。当前目录收录：

- `pi-deepseek-book-translation`
- `write-technical-literature-review`

## 使用

在仓库目录运行：

```bash
uv sync
uv run my-skills list
uv run my-skills install --all --target ~/.codex/skills
```

安装单个 skill：

```bash
uv run my-skills install write-technical-literature-review --target /path/to/skills
```

默认采用目录复制。开发时若希望目标始终跟随本仓库内容，可使用：

```bash
uv run my-skills install --all --target /path/to/skills --link
```

如果目标中存在不同内容，命令会拒绝覆盖。显式传入 `--force` 后，原目录会先移动到目标目录下的 `.skill-manager-backups/`，再进行安装。卸载也保留可恢复备份：

```bash
uv run my-skills remove pi-deepseek-book-translation --target /path/to/skills
```

不传 `--target` 时，默认安装到 `$CODEX_HOME/skills`；未设置 `CODEX_HOME` 时使用 `~/.codex/skills`。

同时保留了较短的 `skills` 命令别名。

## 开发

skill 源文件位于 `src/my_skills/skills/`。新增一个 skill 时，将含有有效 `SKILL.md` 的完整目录放入其中，且目录名必须与 frontmatter 的 `name` 相同。

```bash
uv run pytest
uv build
```
