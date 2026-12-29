# CAD SketchUp Skill

[English](README.en.md) · [安装与排错](docs/setup.md) · [技能正文](skills/cad-sketchup/SKILL.md) · [更新记录](CHANGELOG.md)

给能读写本地文件、运行脚本的 AI 智能体用的 CAD 制图和 SketchUp 建模技能。适合建筑、室内、景观、展陈的课程作业、毕业设计和方案图。

它主要管三件事：

- **动手前先对资料**：列出冲突、缺项和做不到的，一次问清，不擅自添加。
- **图和模型用同一份坐标**：改一个门宽，图纸尺寸和模型洞口一起变。
- **交付前从成品里量**：面积、数量、间距、尺寸从 DXF 和 SKP 文件读回来，不靠估。

![12 座阅览室平面，由示例脚本生成](docs/reading-room-plan.png)

![同一份数据生成的 SketchUp 模型](docs/reading-room.png)

## 安装

下载完整仓库并解压，在仓库根目录运行其中一条，路径换成你自己的项目文件夹。需要 Python 3.10 以上，推荐 3.12。

~~~shell
python install.py claude --project "D:/Projects/Studio"
python install.py codex --project "D:/Projects/Studio"
python install.py minimax --project "D:/Projects/Studio"
~~~

加 `--dry-run` 只看不装。已经装过旧版的加 `--replace`，旧版会移到旁边的 `skill-backups`，不会删除。也可以手动把 `skills/cad-sketchup` 文件夹放到[对应位置](docs/setup.md)。

装好后重开会话。Claude Code 用 `/cad-sketchup`，Codex 用 `$cad-sketchup`，其他智能体直接让它读 SKILL.md。

## 怎么用

| 工作 | 可以直接这样说 |
|---|---|
| 按图建模 | 按附件平面图建 SketchUp 模型。先核对柱网、门窗和楼梯，有对不上的一次列给我。 |
| 画方案 | 这是课程作业，80 平方米咖啡店。先列缺的尺寸和你的假设，再画平面。 |
| 返修 | 在上一版上改红圈这三处，别的不动，另存新版本，告诉我还牵连了什么。 |
| 只检查 | 检查这张 DXF 的尺寸、面积和图面，先列问题，不改。 |

## 不用 AI 也能跑的脚本

~~~shell
python -m pip install -r requirements.txt
python skills/cad-sketchup/scripts/doctor.py
python skills/cad-sketchup/scripts/library.py demo --width 9000 --depth 6500 --door 1500
python skills/cad-sketchup/scripts/cad_check.py lint demo/library.dxf
~~~

| 脚本 | 做什么 | 需要 |
|---|---|---|
| `doctor.py` | 找本机的 SketchUp、AutoCAD 和依赖 | Python |
| `library.py` | 生成示例阅览室的图和建模脚本 | ezdxf，`--su-only` 时不用 |
| `cad_check.py` | 从 DXF 量面积、数量、间距，查压字和假尺寸，比较两版，出预览 | ezdxf，预览另需 matplotlib |
| `acad_convert.py` | DWG 和 DXF 互转，并重开审计 | Windows、AutoCAD |
| `su_run.py` | 后台运行 SketchUp，建模、存盘、出图、量数 | Windows、SketchUp 桌面版 |

逐步说明见[示例](skills/cad-sketchup/references/demo.md)。

## 能做到哪，做不到哪

随包脚本能自动生成的只有示例阅览室。真实项目由智能体按你的资料另写脚本，效果取决于资料、模型和软件环境。检查脚本找的是疑点，不会判断设计好不好。结果用于作业和方案交流，**不能代替结构、消防、无障碍等专业审查，不能直接施工。**

| 环境 | v2.0.0 验证情况 |
|---|---|
| Windows 11、Python 3.12、ezdxf 1.4.5 | 自动测试全部通过 |
| SketchUp 2024 桌面版 | 后台建模、存盘、重开量数、出图通过 |
| AutoCAD 2025 命令行 | DXF 转 DWG、转回比对、审计通过 |
| Codex、Claude Code、MiniMax | 三种目录的安装和升级通过，本版没有在各自会话里实测加载 |
| macOS、Linux、其他 SketchUp 和 AutoCAD 版本 | 未测试 |

[贡献和测试](CONTRIBUTING.md) · [MIT License](LICENSE)

软件、模型服务、素材和字体由用户自行准备。仓库不含 API 密钥、第三方软件和客户资料。
