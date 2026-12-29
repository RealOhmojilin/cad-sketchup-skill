# 贡献与测试 / Contributing

~~~shell
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
~~~

测试在临时文件夹里运行，覆盖安装与升级、示例尺寸、检查脚本能否找出故意做错的图、量数、比较和预览。目前没有配置自动 CI。

需要真实软件的测试默认跳过。在装有 SketchUp 和 AutoCAD 的 Windows 上，先关掉 SketchUp，再在 PowerShell 里运行：

~~~powershell
$env:CAD_SKILL_DESKTOP = "1"
python -m unittest discover -s tests -v
~~~

改了 Ruby 或 `su_run.py`、`acad_convert.py` 后必须跑这一组，并看一眼导出的图。

提交时写明系统、软件版本、运行的命令和实际结果。请用原创小样复现问题，不要提交密钥、本机日志、客户图纸、受限素材或授权软件。

English: run the commands above. Desktop tests need Windows with SketchUp and/or AutoCAD and `CAD_SKILL_DESKTOP=1`. There is no CI yet. Report your OS, versions, commands and actual results, and never submit client files or keys.
