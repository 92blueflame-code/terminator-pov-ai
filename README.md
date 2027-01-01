<p align="center"><img src="docs/intro.webp" width="640" alt="Sunglasses being put on"></p>

# Terminator POV AI

Put the glasses on and your video gets machine vision: car models, watches, brands, license plates, clothing, people and text, each with a clean label. It runs on your own PC.

**[Download TerminatorPOV.exe](https://github.com/92blueflame-code/terminator-pov-ai/releases/latest/download/TerminatorPOV.exe)** (Windows 10/11, 64-bit, about 440 MB, nothing to install)

The first start unpacks the app and takes a little longer. The exe is not code-signed, so Windows may say "Windows protected your PC": choose **More info**, then **Run anyway**.

| Surveillance | Neon + Terminator vision |
| --- | --- |
| ![App with a labeled McLaren P1](docs/app.jpg) | ![The same frame in red machine vision](docs/neon.jpg) |

## What it recognizes

- 273 kinds of things, from people, cars and watches to bags, signs, animals and furniture
- 327 car models, 55 watches and 316 brands by name
- Text in the picture, including brand names and license plates
- Colors, clothing, the kind of scene, and a guess at well-known places

Names come with a score. They are guesses by a model: below about 70%, check for yourself. Age, sex and place are estimates from looks and are often wrong. Please only analyze people with their consent.

## Use

1. Open a video or drop it on the window.
2. Pick a style, a vision mode and how much to label. **Only show** limits labels to what you type, such as `rolex, honda`.
3. Press **Analyze and export video**, or **Save report** for a second-by-second list. Both are saved in Downloads.

A DirectX 12 graphics card makes it several times faster; without one it uses the processor.

Videos are not uploaded. The one exception is the optional online scan, which you start yourself: it sends frames to Google Gemini with your own API key.

## Claude Code skill

```
/plugin marketplace add 92blueflame-code/terminator-pov-ai
/plugin install terminator-pov@terminator-pov-ai
```

Then ask, for example, "what car is in this video?" or "put the Terminator HUD on clip.mp4".

## Command line

```powershell
.\TerminatorPOV.exe --analyze clip.mp4 --out clip_hud.mp4 --report clip_report | Out-Host
```

All options are in [SKILL.md](skills/terminator-pov/SKILL.md).

## Build it yourself

```powershell
pip install -r requirements.txt pyinstaller
python tools/get_models.py
python main.py
python build.py
```

`main.py` runs the app from source, `build.py` makes `dist/TerminatorPOV.exe`.

## License

[AGPL-3.0](LICENSE). Models and libraries are listed in [THIRD_PARTY.md](THIRD_PARTY.md). Not affiliated with the Terminator films or any brand named here.
