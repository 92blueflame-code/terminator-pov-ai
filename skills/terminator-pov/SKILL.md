---
name: terminator-pov
description: Analyze a video file on this Windows PC and name what is in it (car models, watches, brands and logos, readable text, people, objects, scene), then make a Terminator-style annotated video and/or a second-by-second report. Use for "/terminator-pov", "what car / watch / brand is in this video", "put the Terminator HUD on this clip", "analyze this video".
---

# Terminator POV AI

Everything runs through one file, `TerminatorPOV.exe`. Videos stay on the PC.

## 1. Find the exe

Look in this order: a path the user gave, `%LOCALAPPDATA%\TerminatorPOV\app-*\TerminatorPOVApp.exe` (present after the first start), `~\Downloads\TerminatorPOV.exe`, `~\Desktop\TerminatorPOV.exe`.

If it is not there, ask the user before downloading it (about 440 MB):
`https://github.com/92blueflame-code/terminator-pov-ai/releases/latest/download/TerminatorPOV.exe`

## 2. Run it without a window

It is a windowed program, so PowerShell only waits for it when its output is piped:

```powershell
& "C:\path\TerminatorPOV.exe" --analyze "C:\clip.mp4" --out "C:\clip_hud.mp4" --report "C:\clip_report" | Out-Host
```

Exit code 0 prints the files it wrote, 1 prints `error: ...`. Expect roughly 3 to 5 seconds of work per second of video on a graphics card and several times more with `--cpu`. Run long videos in the background.

| Option | Values |
| --- | --- |
| `--out MP4` | annotated video (leave out for only a report) |
| `--report BASE` | writes `BASE.html`, `BASE.txt`, `BASE.json` |
| `--style` | `hud`, `neon` |
| `--colors` | `type`, `white`, `red`, `gender` |
| `--detail` | `main`, `smart`, `all` |
| `--vision` | `normal`, `terminator`, `nightvision`, `thermal`, `xray` |
| `--find "car, watch, rolex"` | label only these |
| `--targeting` | targeting frame and scan line |
| `--no-header` | no REC header |
| `--cpu` | do not use the graphics card |

To open the app instead, start the exe with no options, or with a video path.

## 3. Answer

Read `BASE.json`. Lead with the `identified` list and its times, then the text that was read. Percentages are the model's own score, not proof: say "looks like" below about 70%, and check a frame yourself when the answer matters. Age, sex and place are guesses from looks; do not present them as facts or use them to identify a person.
