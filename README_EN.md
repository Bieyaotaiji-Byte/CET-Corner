<div align="center">

[简体中文](README.md) · **English**

# CET-Corner

**An anime study companion for your Windows desktop. Hear a sentence, recall its key phrase, then try it in your own essay.**

<img alt="Windows desktop widget" src="https://img.shields.io/badge/Windows-Desktop-29435C">
<img alt="200 patterns and 400 examples" src="https://img.shields.io/badge/200_patterns-400_examples-8D633A">
<a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/License-MIT-725C78"></a>

</div>

CET-Corner includes 200 reusable patterns for China’s College English Test (CET-4 and CET-6). Each pattern has two original English examples on different topics, Chinese translations and a writing tip. The eight categories cover openings, charts and cartoons, opposing views, causes, evidence, effects, recommendations and conclusions.

<p align="center"><img src="assets/demo.gif" width="500" alt="The desktop companion opens a writing pattern, switches examples and demonstrates reading and recall"></p>

## Get started

Download **CET-Corner.exe** for Windows x64 from the latest GitHub Release. The macOS Apple Silicon package is being built and is not yet available. On Windows, press **Win+D** to see the card on the desktop. Right-click the **C** tray icon for appearance, filters and window controls. Your library, favorites and study history stay on your computer.

The macOS build is not signed with an Apple Developer certificate or notarized, so macOS may require permission in Privacy & Security on first launch. Intel Macs are not covered by the arm64 build. Offline speech and login startup currently work only on Windows; desktop positioning and background adaptation may differ on macOS. macOS settings are stored in `~/.config/CET-Corner/` by default.

| To | Use |
| --- | --- |
| Practice a pattern | Hover over the card. Switch from **万能骨架** (template) to **真题套用** (examples), then select a topic. Bracketed slots show what to replace. |
| Recall it from memory | Click the eye to cover key phrases. Hover over the sentence or click **揭晓** to reveal them. Revealing or mastering a pattern counts once per day toward a five-pattern goal. |
| Hear an example offline | Click the speaker. Template view reads the first complete English example. Example view reads the selected topic. Click again to stop. The app uses installed Windows voices and gives English voices priority. |
| Find a pattern before an exam | With the card focused, press **Ctrl+F**, or open **考前速查** from the card or tray menu. Search English, Chinese or topics and combine level, category and favorites filters. Click a result or press **Enter** to show it on the card. |
| Change your companion | Drop a local PNG, WebP or animated GIF onto the card. For multiple poses, place `idle.png`, `hover.png` and `happy.png` in `%APPDATA%\CET-Corner\mascots\` and reload them from **陪读与动效**. |

Four themes share the same controls, including the quick finder. [Theme gallery](assets/themes.png) · [Pattern finder](assets/browser.png)

This fork includes three-pose companions for Wu Yaohui and Ls. Switch between them from the tray menu under **陪读与动效 → 选择陪读角色**; choose automatic/user artwork to restore the usual custom-art priority. Wu Yaohui's companion includes an iron golem and poppy easter egg, with a special double-click line. Ls uses the normal interaction.

## Run from source

Use a 64-bit Python 3.10+ installation. These PowerShell commands use Python 3.12 and run from the project root.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe scripts\validate_data.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py
```

To build the portable Windows executable, run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\build.ps1`. The output is `dist\CET-Corner.exe`.

Add personal material in `%APPDATA%\CET-Corner\custom_sentences.json`, then choose **数据与系统 → 重新加载句库**. A matching ID overrides a built-in entry. [JSON example and field guide](README.md#custom-library)

The code, original writing library and included character illustrations are released under the [MIT License](LICENSE).
