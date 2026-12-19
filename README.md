# CAD SketchUp Skill

[English](README.en.md) · [安装与排错](docs/setup.md) · [技能正文](skills/cad-sketchup/SKILL.md) · [下载示例 DXF](docs/reading-room.dxf)

给能读写本地文件、运行脚本的 AI 智能体一套 CAD 制图和 SketchUp 建模流程。从核对底图和尺度开始，让平面与模型共用同一份几何数据，返修后复开、复量并记录未核项。

**先试一个能量尺寸的例子。** 下图是随包脚本生成并复开的 12 座阅览室。改动一个门洞宽度，CAD 标注、两侧墙端点和 SU 过梁会一起变化。

![SketchUp 实际视口，12 座阅览室](docs/reading-room.png)

## 选一种方式开始

| 目的 | 使用方式 |
|---|---|
| 给已有的智能体安装 | 下载完整仓库，解压后执行下面一条安装命令 |
| 从已有压缩包手动安装 | 把含 SKILL.md 的 cad-sketchup 文件夹放到[宿主对应目录](docs/setup.md) |
| 没有智能体，先看成品 | 打开[示例 DXF](docs/reading-room.dxf)，或者直接运行阅览室脚本 |
| 只要建模脚本 | 用 Python 加 --su-only，无需安装 ezdxf |

在仓库根目录运行。推荐 Python 3.12，安装器需 Python 3.10 或更新版本。把路径换成已有的目标项目目录，三条命令选一条。

~~~shell
python install.py codex --project "D:/Projects/Studio"
python install.py claude --project "D:/Projects/Studio"
python install.py minimax --project "D:/Projects/Studio"
~~~

安装器只复制本地技能文件。加 --dry-run 可预览，目标已存在时停止。打开目标项目的新会话，Codex 用 $cad-sketchup，Claude Code 用 /cad-sketchup。其他宿主可以直接要求助手读取安装后的 SKILL.md。

> $cad-sketchup 用自带的 library.py 做一个 10 米 × 7 米的 12 座阅览室，居中门洞 1.8 米。生成 DXF 和 SketchUp 脚本，在可用的桌面版 SketchUp 里另存 SKP。复开核对门洞和座位数，明确哪些步骤未执行。

## 不用 API 也能跑的示例

在空白工作目录中保存输出，下面以仓库下尚不存在的 demo 为例。推荐先建[虚拟环境](docs/setup.md)。macOS 或 Linux 可将 python 换成 python3。

~~~shell
python -m pip install -r requirements.txt
python skills/cad-sketchup/scripts/doctor.py
python skills/cad-sketchup/scripts/library.py demo --width 9000 --depth 6500 --door 1500
~~~

1. 打开 demo/library.dxf，查看两排阅读桌、窗和门洞标注。单位为毫米。
2. 用 SketchUp 桌面版打开全新空模型，清除默认人物。检查 demo/library.rb 后，在 Ruby 控制台粘贴脚本打印的 load 命令。保留旁边的 library.json。
3. 另存 SKP，重新打开检查 9000 × 6500 外包、1500 × 2200 门洞、12 把同定义座椅、2 张桌、2 组书架和 2 片玻璃。实际共 31 个顶层实例。
4. 改用新目录名和 --door 1800 再运行。居中门洞两侧各退 150 mm，房间外包不变。

参数范围为宽 8000–14000、进深 6000–10000、门洞 900–2000，均为整数毫米。示例只做方案表达，省略顶棚、门扇和窗框。[另一个小房间示例及操作细节](skills/cad-sketchup/references/demo.md)。

## 如何用到自己的项目

| 工作 | 可以直接发给智能体的要求 |
|---|---|
| 按 DWG 建模 | 按附件原图保留柱网和外轮廓，先叠图核对楼梯和洞口，再分层建模。给我可编辑彩模和必要场景。 |
| 设计新空间 | 为 80 平方米咖啡店安排点单、取餐和回收动线，先列缺失尺寸与假设，再画平面。 |
| 局部返修 | 从指定的 R03 副本接续，只改入口坡道，同步平面和剖面。保留其他区域和场景，另存 R04 并复量。 |

随包的确定性脚本覆盖小房间和阅览室。复杂项目由智能体结合实际资料另写脚本，完成度取决于底图质量、模型能力、工具和复核。DXF 转 DWG 需兼容软件，生成 SKP 需相应本机工具。结果用于方案交流，未经专业复核不得直接施工。

## 兼容情况

| 组合 | v1.0.0 本地验证 |
|---|---|
| Codex | 项目级安装与本地技能发现通过 |
| Claude Code | 目录安装及从安装副本运行脚本通过，未在 Claude Code 会话实测 |
| MiniMax 本地智能体 | 按支持 .minimax/skills 的版本测试目录安装，未验证宿主加载 |
| MiniMax 或 DeepSeek API | 可选用兼容宿主，按宿主安装，未调用远程模型测试 |
| Python 3.12 + ezdxf 1.4.5 | Windows 下测试了两个示例、尺寸变体、重名保护和越界参数 |
| SketchUp 2024 桌面版 | Windows 下阅览室保存、复开、复量及非空模型保护通过 |

[环境与兼容说明](docs/setup.md) · [贡献和测试](CONTRIBUTING.md) · [MIT License](LICENSE)

软件、模型服务、素材和字体由用户自行准备。仓库不含 API 密钥、第三方软件或客户工程。
