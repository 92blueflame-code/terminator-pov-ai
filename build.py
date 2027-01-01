"""python build.py  ->  dist/TerminatorPOV.exe (single file, nothing to install)

Needs Windows, the packages in requirements.txt, pyinstaller, and models/ (python tools/get_models.py)."""
import hashlib, os, shutil, struct, subprocess, sys, zipfile
ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
CSC = r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--log-level", "WARN", "build.spec"], check=True)
payload = os.path.join("build", "payload.zip")
with zipfile.ZipFile(payload, "w", zipfile.ZIP_DEFLATED, compresslevel=5) as z:
    for d, _, fs in os.walk(os.path.join("dist", "app")):
        for f in fs:
            p = os.path.join(d, f)
            z.write(p, os.path.relpath(p, os.path.join("dist", "app")).replace("\\", "/"))
with open(payload, "rb") as f:
    build_id = hashlib.file_digest(f, "sha256").hexdigest()[:10]
with open("build/Build.cs", "w") as f:
    f.write(f'static class BUILD {{ public const string Id = "{build_id}"; }}\n')
out = os.path.join("dist", "TerminatorPOV.exe")
subprocess.run([CSC, "/nologo", "/target:winexe", "/platform:x64", "/optimize", "/win32icon:assets\\app.ico", "/win32manifest:launcher\\app.manifest",
                "/resource:assets\\splash.png,splash.png", "/r:System.IO.Compression.dll", "/r:System.Windows.Forms.dll", "/r:System.Drawing.dll",
                "/out:" + out, "launcher\\Launcher.cs", "build\\Build.cs"], check=True)
with open(out, "ab") as o, open(payload, "rb") as f:
    shutil.copyfileobj(f, o, 1 << 20)
    o.write(struct.pack("<q", os.path.getsize(payload)) + b"TPOVZIP1")
os.remove(payload)
print(out, os.path.getsize(out) // 1048576, "MB, build", build_id)
