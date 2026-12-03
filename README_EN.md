<div align="center">

[简体中文](README.md) · **English**

# CET-Corner · CET-4 and CET-6 Writing, at Your Desk Corner

**A good English sentence in the corner of your desk. Three to five minutes to learn one pattern, then make it yours in an essay.**

<img alt="Windows x64" src="https://img.shields.io/badge/Windows-x64-29435C">
<img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-426B83">
<img alt="PySide6" src="https://img.shields.io/badge/Qt-PySide6-39705F">
<img alt="200 patterns and 400 examples" src="https://img.shields.io/badge/200_patterns-400_examples-8D633A">
<a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/License-MIT-725C78"></a>

</div>

<p align="center"><img src="assets/demo.gif" width="720" alt="The real app with Page and Inkdrop, plus template, topic comparison, read-aloud and recall controls"></p>

CET-Corner is a small writing practice app that stays in the corner of your desktop. This edition is built around one short daily loop: understand a pattern, compare it across topics, recall its key phrase, and carry it into your own writing. No big study plan required.

## Your three-to-five-minute loop

| Step | Do this | Why it helps |
| --- | --- | --- |
| 1. Pick a template | Open the card and start in **万能骨架** (Template). The badge names the grammar move, and **开 / 论 / 结** shows whether it belongs in an opening, body paragraph, or conclusion. | You take away a structure you can actually use. |
| 2. Compare two topics | Switch to **真题套用** (Examples), then click two topic chips to see the same pattern reworded for different contexts. The English and Chinese change together. | You see how a pattern travels, instead of memorizing a whole essay. |
| 3. Hide the phrase and recall | Click the eye to cover the key phrases. Complete them in your head, then hover the sentence or click **揭晓** (Reveal). | “I’ve seen it” becomes “I can bring it back.” |
| 4. Apply it to a new topic | Click Copy for the current template, or right-click Copy and choose **复制全套** (Copy full set) to take the bilingual template, both examples, key phrases, and usage tip. Rewrite it for a prompt of your own. | Input turns into output. |
| 5. Reach five distinct patterns | Revealing or marking **已掌握** (Mastered) logs one practice per pattern per day. The fifth distinct pattern completes the daily goal, and Page or Inkdrop celebrates with you. | Five small sentences a day beat ten pages at once. |

One pattern, two topics, one recall, one rewrite. That little stretch at the desk corner is the whole core.

## Meet Page and Inkdrop

This edition has two original fictional study companions: **星页 (Page)** and **墨点 (Inkdrop)**. Page likes to spread good sentences out like pages; Inkdrop lets key words settle like ink on paper. Each has three poses — **idle, hover, and celebration** — and exists only to keep you company while you finish the sentence in front of you.

- **Switch characters**: choose **陪读与动效 → 选择陪读角色** (Companion & effects → Choose companion) in the tray or menu bar. The app remembers your choice.
- **Use your own art**: drop a transparent **PNG or WebP** or an animated **GIF** onto the card or companion. The app saves it to `mascots/` in your user data folder and keeps using it after a restart.
- **Build a three-pose set**: choose **陪读与动效 → 打开看板娘素材目录** (Companion & effects → Open companion artwork folder), add `idle.png`, `hover.png`, and `happy.png`, then choose **重新读取目录角色** (Reload companion folder).
- **Pick automatically**: **自动 / 用户素材** (Automatic / User artwork) prefers your folder. If there is no usable custom art, the app uses the bundled poses; if those are unavailable too, it draws a blinking cat-eared star mascot.

A new favorite or mastered pattern brings out the happy pose, a hop, and a comic speech bubble. **陪读与动效** has separate toggles for the companion, typewriter effect, and ambient animation. Both characters are original fictional designs, not based on any real person.

## Download and platforms

**Run the Page and Inkdrop edition from source for now.** Older installers do not include the artwork shown here.
See the steps below for Windows x64 and Apple Silicon (arm64) Macs.

The guide below follows the current source. Known platform limits:

- Offline read-aloud and startup at login are Windows-only.
- On macOS, use the menu bar icon to control the window, and settings default to `~/.config/CET-Corner/`; desktop mode may behave differently.
- Intel Macs have no dedicated build.

### Windows quick start

1. Launch the app, then press **Win + D** to look at the top-right corner of the desktop.
2. To keep the card above other windows, right-click the **C** notification-area icon and choose **窗口设置 → 显示模式 → 置顶悬浮** (Window settings → Display mode → Always on top). The icon may be in the overflow menu.

Click the tray icon to show or hide the card; right-clicking the card opens the same menu. Launching the app again brings back the existing card. Choose **退出 CET-Corner** to quit.

## Small controls on the card

| To | Use |
| --- | --- |
| Listen and repeat (Windows) | Click the speaker. Template view reads the first complete English example; Example view reads the selected topic. The companion looks like it’s listening. Click again to stop. |
| Focus your practice | Under **筛选** (Filters), combine level and writing category, or turn on **仅看收藏集** (Favorites only). If no favorites match, the card shows a notice and temporarily offers other patterns in the current range. |
| Review or skip | Click **收藏** (Favorite) or **已掌握** (Mastered) to toggle either mark. **换一句** (Next pattern) prioritizes unmastered patterns you haven’t seen recently. Once the current range is fully mastered, the card cycles through it for review. |
| Move the card | Hover to expand it, then drag the level badge at the top. The card snaps to screen edges. Lock it in place or reset it to the top right under **窗口设置** (Window settings). |
| Check the exam countdown | Set the date under **窗口设置 → 设置考试日期** (Window settings → Set exam date). With the countdown off, the top-right corner shows today’s month and day. |

Read-aloud uses Windows PowerShell and installed system voices. It prefers an English voice and falls back to the system default. Switching to another reading, hiding the card, or quitting stops playback. If reading fails, the card prompts you to check voice settings or audio output.

## Quick finder

Right-click the card or tray icon and choose **浏览全部句式 / 考前速查…**, or press **Ctrl+F** with the card focused. Search by pattern name, fixed phrase, Chinese translation, or topic, and combine level, category, and **仅看收藏** (Favorites only). For example, search for **倒装** and select CET6 to review CET-6 inversion patterns. Click a row or select it with the arrow keys and press **Enter** to send it back to the main card. Finder filters and daily recommendation filters are independent.

<p align="center"><img src="assets/browser.png" width="760" alt="The quick finder filtering by level, category and keyword, with the companion still on the main card"></p>

## Four desk-corner themes

Under **外观 → 主题** (Appearance → Theme), choose **樱花学院**, **星穹夜语**, **漫画分镜**, or **赛博机能**. New installations use **樱花学院**; when upgrading, older themes map to the matching new theme.

<p align="center"><img src="assets/themes.png" width="950" alt="The same pattern across four real themes, showing phrase highlights, exam countdown, speaker button and companion"></p>

Under **外观 → 显示风格** (Appearance → Display style), choose **壁纸浮字 · Floating Ink** or **常驻对话框** (Persistent card). Both support hover to study. On Windows, Floating Ink adjusts the text color to the background brightness. Panel opacity and three font sizes have separate settings.

## Daily study history

Streaks count local calendar days with recorded practice. If you practiced yesterday and haven’t started today, the app keeps yesterday’s streak. Simply opening or browsing the app doesn’t log practice. At local midnight the daily count resets and the card picks a new recommendation; restarting on the same day restores that day’s recommendation for the same filters. Preferences, favorites, mastered patterns, and daily practice history are saved in `config.json` in your user data folder.

## Run from source

Use 64-bit Python 3.10 or newer and run the commands from the project root containing `main.py`. The examples use Python 3.12. If you only want to run the app, install `requirements.txt` in place of `requirements-dev.txt` and skip pytest.

<details>
<summary>Windows (PowerShell)</summary>

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe scripts\validate_data.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py
```

You can also launch the app with `.\.venv\Scripts\pythonw.exe main.py`. To start the app at Windows login, enable **数据与系统 → 开机自启** (Data & system → Start at login). If you move the app, launch it from the new location and toggle that option off and on to update the startup path.

</details>

<details>
<summary>macOS (Apple Silicon)</summary>

Use native arm64 Python.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python scripts/validate_data.py
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q
.venv/bin/python main.py
```

</details>

<a id="custom-library"></a>

## Add IELTS, graduate entrance exam, or personal examples

1. In the tray or menu bar, choose **数据与系统 → 打开用户数据目录** (Data & system → Open user data folder). On Windows this is usually `%APPDATA%\CET-Corner`. On macOS it defaults to `~/.config/CET-Corner/`.
2. Save the complete example below as a UTF-8 file named `custom_sentences.json` in that folder.
3. Choose **数据与系统 → 重新加载句库** (Reload writing library), then find the entry under **筛选 → 等级 → IELTS**. New levels and categories appear automatically.

<details>
<summary>Complete JSON example</summary>

```json
[
  {
    "id": "ielts-transport-001",
    "level": "IELTS",
    "category": "公共交通",
    "en": "A later last bus would put evening classes within reach of students who live outside the city.",
    "highlights": ["would put", "within reach of"],
    "zh": "把末班车时间推迟，能让住在城外的学生也有机会参加晚课。",
    "position": "body",
    "score": 4,
    "pattern_name": "把措施和受益者联系起来",
    "template": "[可行的调整] would put [机会] within reach of [受益人群].",
    "template_zh": "[可行的调整]能让[受益人群]也有机会获得[机会]。",
    "examples": [
      {
        "topic": "公共交通",
        "en": "A later last bus would put evening classes within reach of students who live outside the city.",
        "zh": "把末班车时间推迟，能让住在城外的学生也有机会参加晚课。"
      },
      {
        "topic": "职业培训",
        "en": "Paid study leave would put training within reach of workers who cannot afford unpaid time off.",
        "zh": "带薪学习假能让承担不起无薪休假的员工也有机会参加培训。"
      }
    ],
    "topics": ["交通公平", "继续教育"],
    "tip": "用 put something within reach of someone 把政策与具体受益人联系起来，再说明他们原来面临什么障碍。"
  }
]
```

</details>

The `id` is the stable identifier for favorites and study history. Each ID must be unique within the file. A custom entry with the same ID as a built-in entry takes precedence. The `highlights` and `topics` fields are arrays of nonempty strings. Highlighted phrases must match the text in `en` exactly. Choose fixed phrases shared by the template and its examples.

Older nine-field libraries still work. If you omit `examples`, the app uses the entry’s `en` and `zh` as one example. If you omit `template_zh`, it labels the original translation as a reference. Optional `position` values are `opening`, `body`, or `ending`, and `score` can be 4 or 5. You can define your own levels and categories. If the custom file has an error, the card shows the reason and continues with the built-in library.

## Maintenance and packaging

<details>
<summary>Maintain the built-in library</summary>

The eight category files are in `data/packs/`. After editing them, rebuild and validate the combined library from the project root. The script checks category quotas, IDs, unique templates, slots in both languages, whether the examples follow their templates, and exact highlight matches. It writes `data/sentences.json` after all checks pass.

```powershell
.\.venv\Scripts\python.exe scripts\validate_data.py --merge
.\.venv\Scripts\python.exe scripts\validate_data.py
```

On macOS, substitute `.venv/bin/python` for the Python path on both lines.

</details>

<details>
<summary>Package for Windows x64</summary>

Run in Windows PowerShell. The script draws the app icon and produces the single-file `dist\CET-Corner.exe`. The build bundles the writing library and character artwork, and excludes unused modules such as Qt WebEngine, Multimedia, and Qt Quick.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\build.ps1
.\dist\CET-Corner.exe
```

</details>

<details>
<summary>Package for macOS (Apple Silicon) and GitHub Actions</summary>

Use the arm64 virtual environment above and a fresh output directory.

```bash
build_dir="$(mktemp -d)"
CET_BUILD_PYTHON="$PWD/.venv/bin/python" CET_BUILD_DIR="$build_dir" bash scripts/build-macos.sh
```

The app is at `$build_dir/dist/CET-Corner.app`. The script verifies the code signature. The build has no Apple Developer certificate signing or notarization configured.

[Build desktop packages](.github/workflows/release.yml) runs on manual dispatch. The Windows and macOS arm64 jobs each validate the library, run pytest, and build a package. They upload `CET-Corner.exe` and `CET-Corner-macOS-arm64.zip` (containing `CET-Corner.app`), respectively, as artifacts of that Actions run. The workflow does not publish a GitHub Release automatically.

</details>

## About this edition and license

This repository is maintained from [jiushu6669/CET-Corner](https://github.com/jiushu6669/CET-Corner), with upstream credit and the [MIT License](LICENSE) preserved. The code, built-in writing library, and bundled character artwork are released under MIT; this edition’s documentation is reorganized around the desk-corner practice loop above.
