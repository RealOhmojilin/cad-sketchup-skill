# 安装、环境与排错

## 安装位置

在 GitHub 点 Code，选 Download ZIP，完整解压。能看到 `install.py`、`skills` 的那一层是仓库根目录。

| 智能体 | 装好后项目里应有 | 调用 |
|---|---|---|
| Codex | `.agents/skills/cad-sketchup/SKILL.md` | `$cad-sketchup` |
| Claude Code | `.claude/skills/cad-sketchup/SKILL.md` | `/cad-sketchup` |
| 支持本地技能的 MiniMax | `.minimax/skills/cad-sketchup/SKILL.md` | 让它读取该文件 |

- 装到所有项目：`python install.py claude --user` 或 `python install.py codex --user`。
- 升级：加 `--replace`。旧版移到同一目录下的 `skill-backups`，确认没问题后可自行删除。
- 卸载：移走 `cad-sketchup` 文件夹。
- 位置跟着智能体走，不跟着模型走。例如在 Claude Code 里接别家模型，仍用 `claude`。

参考 [Codex Skills](https://developers.openai.com/codex/skills/)、[Claude Code Skills](https://code.claude.com/docs/en/skills)、[Claude 网页端上传说明](https://support.claude.com/en/articles/12512180-use-skills-in-claude)。网页端读不到你电脑上的 SketchUp 和 AutoCAD，只能生成脚本，再拿到本机运行。

## 依赖

建议用虚拟环境。Windows PowerShell：

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe skills/cad-sketchup/scripts/doctor.py
~~~

macOS 或 Linux 用 `python3 -m venv .venv`，解释器是 `.venv/bin/python`。只装了技能文件夹、没有整个仓库时，运行 `python -m pip install ezdxf==1.4.5 matplotlib`。matplotlib 只有出预览图时需要。安装器不会替你装任何软件。

## 常见问题

| 现象 | 处理 |
|---|---|
| 看不到技能 | 查目录有没有多套一层，例如 `cad-sketchup/cad-sketchup`。重开会话 |
| 找不到 Python | 试 `py -3`，macOS 试 `python3` |
| 找不到 ezdxf | 用运行脚本的同一个 Python 执行 `-m pip show ezdxf` |
| `doctor.py` 找不到软件 | 把 `SKETCHUP_EXE`、`AUTOCAD_EXE` 或 `ACCORECONSOLE_EXE` 设为程序的完整路径 |
| 提示 SketchUp 已经打开 | 保存并关掉窗口再运行。脚本不会替你关 |
| `su_run.py` 超时，提示脚本没启动 | 多半是种子模型由别的版本保存，卡在看不见的警告上。换 `doctor.py` 列出的自带模板 |
| `su_run.py` 超时，提示脚本已启动 | 模型大或脚本慢。拆小，或加大 `--timeout` |
| 失败后留下 `_su_run_` 开头的文件夹 | 里面有日志，用来查原因，看完可以删 |
| Ruby 提示模型不是空的 | 新建空白模型并删掉默认人物。别清空正在用的文件 |
| 提示文件或文件夹已存在 | 换个新名字。脚本不覆盖已有文件 |
| 中文或符号变方框 | 字体里没有这个字，换字体或换写法，例如用 ㎡ |
| 没有 AutoCAD，但要 DWG | 用能另存 DWG 的软件打开 DXF 另存，再重开检查。改后缀没有用 |

`doctor.py` 会显示本机路径，公开求助前先删掉。
