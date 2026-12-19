# 安装、环境与排错

## 下载与安装

从 GitHub 的 Code 菜单下载 ZIP 后完整解压。看到 install.py、skills 和 requirements.txt 的目录是仓库根目录。单独的技能 ZIP 解压后只有 cad-sketchup 文件夹，适合手动安装。不要把整个仓库当作一个技能上传。

| 宿主 | 项目内应看到的文件 | 调用 |
|---|---|---|
| Codex | .agents/skills/cad-sketchup/SKILL.md | $cad-sketchup |
| Claude Code | .claude/skills/cad-sketchup/SKILL.md | /cad-sketchup |
| 支持本地项目技能的 MiniMax | .minimax/skills/cad-sketchup/SKILL.md | 让助手读取该文件，检查其技能列表 |

用 python install.py codex --project . 可装到当前目录。也可用 python install.py claude --user 或 python install.py codex --user 装到用户主目录。先加 --dry-run 检查路径。升级前备份并将旧版移出技能搜索目录，卸载只需移走本次安装的 cad-sketchup 子目录。不要移除项目和其他技能。

Claude 网页端如果提供自定义技能上传，可尝试上传独立技能 ZIP。云端读不到本机桌面软件时，可以下载脚本到本地继续，别把云端生成的脚本当成已交付 SKP。

参考 [Codex Skills](https://developers.openai.com/codex/skills/)、[Claude Code Skills](https://code.claude.com/docs/en/skills)、[Claude 上传说明](https://support.claude.com/en/articles/12512180-use-skills-in-claude)。

## 选择模型

安装位置取决于宿主。比如在 Claude Code 中接 DeepSeek 或 MiniMax 时，使用 claude 安装选项。按服务商文档在本机配置模型，先用空项目试一次读取文件和执行命令。若模型不支持图片，提供可读的尺寸表、DXF 或文字说明。不要在仓库、截图、问题单或提示词中写入 API 密钥。

参考 [DeepSeek 接入 Claude Code](https://api-docs.deepseek.com/quick_start/agent_integrations/claude_code/) 和 [MiniMax 的工具支持说明](https://platform.minimax.io/subscribe/token-plan)。核实所用客户端版本和服务商支持的功能。上述组合没有进行付费 API 测试。

## 隔离依赖

Windows PowerShell 可直接使用虚拟环境的解释器，无需修改脚本执行策略。

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe skills/cad-sketchup/scripts/doctor.py
.\.venv\Scripts\python.exe skills/cad-sketchup/scripts/library.py demo
~~~

macOS 或 Linux 下用 python3 -m venv .venv，后续解释器路径为 .venv/bin/python。仅运行 Ruby 建模脚本时仍需能运行 SketchUp Ruby 的机器。安装器不会自动安装商业软件、Python 包或调用模型。只下载了技能 ZIP 时，在技能目录运行 python -m pip install ezdxf==1.4.5，然后运行 python scripts/library.py demo。

## 常见问题

| 现象 | 处理 |
|---|---|
| 看不到技能 | 核对目录层级，避免 cad-sketchup/cad-sketchup。重开项目会话，检查宿主是否启用项目技能。 |
| 找不到 Python | 确认 python --version；Windows 可尝试 py -3，macOS 可尝试 python3。 |
| 找不到 ezdxf | 用执行脚本的同一解释器运行 -m pip show ezdxf。只有 SU 任务时可跳过 DXF。 |
| 找不到应用 | doctor.py 检查 PATH 和常用安装目录。非标准路径可设置 SKETCHUP_EXE、AUTOCAD_EXE 指向可执行文件，再运行检测。 |
| 只看到 JSON 和 RB | 使用 --su-only 时这是预期结果。用 Ruby 控制台执行输出的 load 命令后另存 SKP。 |
| Ruby 提示空模型 | 打开新的空白副本，退出组编辑，清除默认人物。不要为通过检查而清空正在工作的文件。 |
| 结果目录已存在 | 换成 demo-02 等新名字。第一次因缺依赖中断也可能留下中间件。 |
| 需要 DWG | 在兼容软件另存目标版本，复开核对尺寸、图层、块、字体和布局。改文件后缀不能转换格式。 |
| 能聊天却无法执行 | 检查宿主是否提供文件读写与终端工具，当前工作区是否可写。普通对话界面可先生成脚本，再在本地执行。 |

doctor.py --json 输出本机路径，公开求助前请脱敏。对外部脚本、宏、组件和材质先核查来源与分发授权。
