"""Download the model files from the GitHub release into models/ (they are too big for git)."""
import hashlib, io, os, urllib.request, zipfile
URL = "https://github.com/92blueflame-code/terminator-pov-ai/releases/download/v2.0.0/models.zip"
SHA256 = "7e883ec346a1216df1830bce3012723b3a29ace089e29c6ed30fe898749ff0df"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
NAMES = ["detector.onnx", "identifier.onnx", "knowledge.npz", "yunet_face.onnx"]
print("Downloading models (about 300 MB) ...")
with urllib.request.urlopen(URL) as r:
    data = r.read()
if hashlib.sha256(data).hexdigest() != SHA256:
    raise SystemExit("The download is damaged, please try again.")
os.makedirs(OUT, exist_ok=True)
with zipfile.ZipFile(io.BytesIO(data)) as z:
    for n in NAMES:
        with open(os.path.join(OUT, n), "wb") as f:
            f.write(z.read(n))
print("Saved to", OUT)
