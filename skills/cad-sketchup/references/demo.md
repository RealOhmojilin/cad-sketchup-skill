# 示例：12 座阅览室

用来确认环境能跑，也可以当新项目的起步模板。无客户资料，单位毫米，原点在西南角，X 向东，Y 向北。

## 图纸

~~~shell
python scripts/library.py demo --width 9000 --depth 6500 --door 1500
python scripts/cad_check.py info demo/library.dxf
python scripts/cad_check.py measure demo/library.dxf --block CHAIR
python scripts/cad_check.py lint demo/library.dxf
python scripts/cad_check.py preview demo/library.dxf demo/plan.png --width 1000
~~~

范围：宽 8000–14000，进深 6000–10000，门洞 900–2000，整数。输出文件夹必须是新的。没有 ezdxf 时加 `--su-only`，只出 SketchUp 用的文件。

应该看到：单位 mm，审计 0 错误，椅子 12、桌子 2、书架 2，尺寸 9000、6500、1500，`lint` 没有疑点。

有 AutoCAD 再跑：

~~~shell
python scripts/acad_convert.py demo/library.dxf demo/library.dwg
~~~

## 模型

Windows 桌面版，先确认没有开着的 SketchUp。种子路径从 `doctor.py --json` 的 `seed_templates` 里选一个。

~~~shell
python scripts/su_run.py "种子.skp" --empty --script demo/library.rb --save demo/room.skp --images demo/views
python scripts/su_run.py demo/room.skp --report demo/room.json
~~~

应该看到：顶层 31 个组件，椅子 12 把同一定义，外包 9000 × 6500，高度从 −150 到 3300，两个场景。南门过梁底在 2200。

也可以手动：新建空白模型，删掉默认人物，在 Ruby 控制台执行 `library.py` 打印的 `load` 命令，再另存。模型不是空的时脚本会停下，别为了通过去清空正在用的文件。

## 改成自己的项目

- 在项目文件夹里复制一份 `library.py` 和 `library.rb` 再改，不改技能目录里的。
- `layout()` 放坐标数据，`draw()` 画图，`library.rb` 建模。改平面时三处一起想：数据改了，标注点和检查值也要跟着走。
- `union()` 能把相接的矩形墙合成一个外轮廓，可以直接搬走用。斜墙和弧墙要另写。
- 示例没有门扇、窗框、顶棚和图框，正式图要补。
