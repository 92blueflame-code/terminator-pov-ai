# used by build.py
from PyInstaller.utils.hooks import collect_all, collect_data_files
datas = [("assets/fonts", "assets/fonts"), ("assets/intro", "assets/intro"), ("assets/app.ico", "assets"), ("assets/glasses.png", "assets"),
         ("models", "models"), ("LICENSE", "."), ("THIRD_PARTY.md", ".")]
binaries, hidden = [], []
for pkg in ("rapidocr", "imageio_ffmpeg"):
    d, b, h = collect_all(pkg)
    datas += d; binaries += b; hidden += h
datas += collect_data_files("customtkinter")
a = Analysis(["main.py"], datas=datas, binaries=binaries, hiddenimports=hidden + ["just_playback", "windnd"],
             excludes=["torch", "matplotlib", "pytest", "IPython", "pandas", "paddle", "openvino", "tensorrt", "MNN"])
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="TerminatorPOVApp", console=False, icon="assets/app.ico", upx=False, version="version.txt")
COLLECT(exe, a.binaries, a.datas, name="app", upx=False)
