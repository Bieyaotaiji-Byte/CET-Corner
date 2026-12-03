<div align="center">

[简体中文](README.md) · **English**

# CET-Corner · CET-4 and CET-6 Writing

**An anime study companion for your desktop. Hear a sentence, recall its key phrase, then try it in your own essay.**

<img alt="Windows x64 download" src="https://img.shields.io/badge/Windows-x64-29435C">
<img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-426B83">
<img alt="PySide6" src="https://img.shields.io/badge/Qt-PySide6-39705F">
<img alt="200 patterns and 400 examples" src="https://img.shields.io/badge/200_patterns-400_examples-8D633A">
<a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/License-MIT-725C78"></a>

</div>

## Highlights

- **200 reusable patterns and 400 bilingual examples.** Start with a template whose slots are labeled in Chinese, then switch between two topics to see how the pattern adapts.
- **Recall practice.** Click the eye to cover key phrases and reveal them when you're ready. Your companion celebrates after you practice five different patterns in a day.
- **Offline English read-aloud on Windows.** Click the speaker to hear an English example in a local system voice. Click again to stop.
- **Quick finder.** With the card focused, press **Ctrl+F** to search by level, category, favorites, or keywords in English or Chinese. Click a result to practice it on the card.
- **Custom companions.** Drop a transparent **PNG or WebP** or an animated **GIF** onto the card.

<p align="center"><img src="assets/demo.gif" width="500" alt="Roommates Wu Yaohui and Ls perch on the desktop corner while the card expands to show bilingual examples, read-aloud and recall controls"></p>

## Download and run

- **Windows x64**. Download `CET-Corner.exe` from this repository's **Releases → v0.1.0 → Assets** and double-click it.
- **macOS Apple Silicon (arm64)**. You can run the app from source or package it locally. `CET-Corner-macOS-arm64.zip` is not available in Releases yet.
- **Intel Macs**. No dedicated build is available.

The feature guide below follows the current source. On macOS, use the menu bar icon to control the window. Settings default to `~/.config/CET-Corner/`. Offline read-aloud and startup at login are Windows-only. Desktop mode may behave differently on macOS.

### Using the Windows app

1. Put the downloaded `CET-Corner.exe` in the folder you plan to keep it in and double-click it. The executable bundles Python, Qt, and the writing library.
2. Press **Win + D** to see the card in the top-right corner of the desktop. To keep it above other windows, right-click the **C** notification-area icon and choose **窗口设置 → 显示模式 → 置顶悬浮** (Window settings → Display mode → Always on top). The icon may be in the overflow menu.

Click the tray icon to show or hide the card, or right-click the card to open the same menu. Launching the app again brings back the existing card. Choose **退出 CET-Corner** to quit.

## Practice one pattern on two topics

The library includes **200 patterns and 400 original bilingual examples** across eight categories: openings, cartoons and charts, opposing views, causes, examples and arguments, effects and trade-offs, recommendations, and conclusions. Each category has 12 CET-4 and 13 CET-6 patterns. The examples use common exam topics to show how a pattern adapts. Four and five stars indicate recommended practice priority within the library.

| To | Use |
| --- | --- |
| Learn the pattern | Start with **万能骨架** (Template). The label identifies the grammar and **开 / 论 / 结** marks openings, body paragraphs, or conclusions. **考场用法** explains how to fill the slots and inflect verbs. |
| Compare topics | Select **真题套用** (Examples), then click a topic. The English example and Chinese translation change together. |
| Listen and repeat (Windows) | Click the speaker. Template view reads the first complete English example. Example view reads the selected topic. The companion looks like it's listening. Click again to stop. |
| Recall phrases and log practice | Click the eye to hide key phrases. Recall them, then hover over the sentence or click **揭晓** (Reveal). Revealing or marking a pattern **已掌握** (Mastered) counts once per day per pattern. The fifth distinct pattern completes the daily goal. |
| Pin the card or get another pattern | Hover to expand the card. The pin switches between desktop mode and always on top. The refresh icon shows another pattern. |
| Copy a template, example, or full notes | Click Copy to copy the current template or the selected English example. Right-click Copy and choose **复制全套** to copy the bilingual template, both examples, key phrases, and usage tip. |
| Focus your practice | Under **筛选** (Filters), combine level and writing category or turn on **仅看收藏集** (Favorites only). If no favorites match, the card shows a notice and temporarily offers other patterns within the current level and category. |
| Review or skip | Click **收藏** (Favorite) or **已掌握** (Mastered) to toggle either mark. **换一句** (Next pattern) prioritizes unmastered patterns you haven't seen recently. Once you've mastered the current selection, the card cycles through it for review. |
| Move the card | Hover to expand it, then drag the level badge at the top. The card snaps to screen edges. Lock it in place or reset it to the top right under **窗口设置** (Window settings). |
| Check the exam countdown | Set the date under **窗口设置 → 设置考试日期**. With the countdown off, the top-right corner shows today's month and day. |

Read-aloud uses Windows PowerShell and installed system voices. It prefers an English voice and falls back to the system default. Switching to another reading, hiding the card, or quitting stops playback. If reading fails, the card prompts you to check voice settings or audio output.

## Quick finder

Right-click the card or tray icon and choose **浏览全部句式 / 考前速查…**, or press **Ctrl+F** with the card focused. Search by pattern name, phrase, Chinese translation, or topic, and combine level, category, and **仅看收藏** (Favorites only). For example, search for **倒装** and select CET6 to review CET-6 inversion patterns. Click a row or select it with the arrow keys and press **Enter** to show it on the card. Finder filters are independent of the daily recommendation filters.

<details>
<summary>View the quick finder</summary>
<p align="center"><img src="assets/browser.png" width="570" alt="The quick finder filters patterns by level and keyword"></p>
</details>

## Daily study history

Streaks count local calendar days with recorded practice. If you practiced yesterday and haven't started today, the app shows yesterday's streak. Simply opening or browsing the app doesn't log practice. At local midnight the daily count resets and the card picks a new recommendation. Restarting on the same day restores that day's recommendation for the same filters.

## Choose a theme

Under **外观 → 主题** (Appearance → Theme), choose **樱花学院**, **星穹夜语**, **漫画分镜**, or **赛博机能**. New installations use **樱花学院**. When upgrading, the old white, dark glass, warm paper, and terminal themes map to these themes in that order.

<p align="center"><img src="assets/themes.png" width="950" alt="The same pattern in four themes, showing phrase highlights, exam countdown, speaker button and companion"></p>

Under **外观 → 显示风格** (Appearance → Display style), choose **壁纸浮字 · Floating Ink** or **常驻对话框** (Persistent card). Both support hover to study. On Windows, Floating Ink adjusts the text color to the background brightness. Panel opacity and three font sizes have separate settings.

## Interact with and customize your companion

- The current source includes two built-in roommate mascots, **Wu Yaohui (`wyh`)** and **Ls (`ls`)**, each with idle, hover, and celebration poses. Choose one by name under **陪读与动效 → 选择陪读角色** (Companion & effects → Choose companion) in the tray or menu bar. The app remembers the choice and uses the bundled poses even if the user folder contains images with the same names. Wu Yaohui's artwork hides a small iron golem and a red flower. Double-click the mascot to see an iron golem line. Ls uses the standard interaction.
- Choose **自动 / 用户素材** (Automatic / User artwork) or **重新读取目录角色** (Reload companion folder) to look in the user artwork folder first. If there is no usable custom artwork, the app prefers the bundled `wyh` artwork. If automatic mode finds no usable bundled artwork either, it draws a blinking cat-eared star mascot.
- Drop a local **PNG, WebP, or GIF** onto the card or companion to select it and show a hidden companion. The app saves the image under `mascots/` in the user data folder and remembers it across restarts. You can also choose **陪读与动效 → 打开看板娘素材目录** to put a single image or the three poses `idle.png`, `hover.png`, and `happy.png` there, then choose **重新读取目录角色**.
- Click the companion for a study line. A new favorite or mastered pattern triggers a happy pose, a hop, and a comic speech bubble. **陪读与动效** has separate toggles for the companion, typewriter effect, and ambient animation.

## Run from source

Use 64-bit Python 3.10 or newer and run the commands from the project root containing `main.py`. The examples use Python 3.12. If you only want to run the app, install `requirements.txt` in place of `requirements-dev.txt` and skip pytest.

### Windows (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe scripts\validate_data.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py
```

You can also launch the app with `.\.venv\Scripts\pythonw.exe main.py`. To start the app at Windows login, enable **数据与系统 → 开机自启** (Data & system → Start at login). If you move the app, launch it from the new location and toggle that option off and on to update the startup path.

### macOS (Apple Silicon)

Use native arm64 Python.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python scripts/validate_data.py
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q
.venv/bin/python main.py
```

<a id="custom-library"></a>

## Add IELTS, graduate entrance exam, or personal examples

1. In the tray or menu bar, choose **数据与系统 → 打开用户数据目录** (Data & system → Open user data folder). On Windows this is usually `%APPDATA%\CET-Corner`. On macOS it defaults to `~/.config/CET-Corner/`.
2. Save the complete example below as a UTF-8 file named `custom_sentences.json` in that folder.
3. Choose **数据与系统 → 重新加载句库** (Reload writing library), then find the entry under **筛选 → 等级 → IELTS**. New levels and categories appear automatically.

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

The `id` is the stable identifier for favorites and study history. Each ID must be unique within the file. A custom entry with the same ID as a built-in entry takes precedence. The `highlights` and `topics` fields are arrays of nonempty strings. Highlighted phrases must match the text in `en` exactly. Choose fixed phrases shared by the template and its examples.

Older nine-field libraries still work. If you omit `examples`, the app uses the entry's `en` and `zh` as one example. If you omit `template_zh`, it labels the original translation as a reference. Optional `position` values are `opening`, `body`, or `ending`, and `score` can be 4 or 5. You can define your own levels and categories.

If the custom file has an error, the card shows the reason and continues with the built-in library. Preferences, favorites, mastered patterns, and daily practice history are saved in `config.json` in the same folder. Copy both JSON files to move your study data to another computer.

## Maintain the built-in library

The eight category files are in `data/packs/`. After editing them, rebuild and validate the combined library from the project root. The script checks category quotas, IDs, unique templates, slots in both languages, whether the examples follow their templates, and exact highlight matches. It writes `data/sentences.json` after all checks pass.

```powershell
.\.venv\Scripts\python.exe scripts\validate_data.py --merge
.\.venv\Scripts\python.exe scripts\validate_data.py
```

On macOS, substitute `.venv/bin/python` for the Python path on both lines.

## Package and publish

Install the development dependencies, then run the commands for your platform from the project root. Both builds bundle the writing library and mascot artwork and exclude unused modules such as Qt WebEngine, Multimedia, and Qt Quick.

### Windows x64

Run in Windows PowerShell. The script draws the app icon and produces the single-file `dist\CET-Corner.exe`.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\build.ps1
.\dist\CET-Corner.exe
```

### macOS (Apple Silicon)

Use the arm64 virtual environment above and a fresh output directory.

```bash
build_dir="$(mktemp -d)"
CET_BUILD_PYTHON="$PWD/.venv/bin/python" CET_BUILD_DIR="$build_dir" bash scripts/build-macos.sh
```

The app is at `$build_dir/dist/CET-Corner.app`. The script verifies the code signature. The build has no Apple Developer certificate signing or notarization configured.

### GitHub Actions

[Build desktop packages](.github/workflows/release.yml) runs on manual dispatch. The Windows and macOS arm64 jobs each validate the library, run pytest, and build a package. They upload `CET-Corner.exe` and `CET-Corner-macOS-arm64.zip` (containing `CET-Corner.app`), respectively, as artifacts of that Actions run. The workflow does not publish a GitHub Release automatically.

## License

The code, original writing library, and bundled character artwork are released under the [MIT License](LICENSE).
