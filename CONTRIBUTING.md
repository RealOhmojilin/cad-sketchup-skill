# 贡献与测试 / Contributing

Use Python 3.12 in a fresh environment. Run from the repository root.

~~~shell
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
~~~

Tests run in temporary projects. They cover the three project layouts, dry runs, overwrite protection, DXF readback, parameter boundaries, a non-default door, and the SU-only path. CI does not start SketchUp.

提交改动时注明操作系统、宿主与版本、运行命令、预期和实测结果。用能复现问题的原创小样。不要提交密钥、本机日志、客户底图、受限组件或授权软件。

修改 Ruby 后请在新的空白桌面模型试跑，另存、复开并按 [小样说明](skills/cad-sketchup/references/demo.md) 复量。修改宿主集成时区分目录安装、技能发现、模型实际执行三个层次。
