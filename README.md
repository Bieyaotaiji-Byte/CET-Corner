<div align="center">

**简体中文** · [English](README_EN.md)

# CET-Corner · 四六级桌角金句

**二次元桌角陪读，听一句，默背一句，把好句写进自己的作文。**

<img alt="Windows x64 下载" src="https://img.shields.io/badge/Windows-x64-29435C">
<img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-426B83">
<img alt="PySide6" src="https://img.shields.io/badge/Qt-PySide6-39705F">
<img alt="200 条骨架和 400 个双语范例" src="https://img.shields.io/badge/200_条骨架-400_个范例-8D633A">
<a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/License-MIT-725C78"></a>

</div>

## 亮点速览

- **200 个万能句式 / 400 个双语范例**。先看带中文填空槽的骨架，再切换两个话题，比较同一种表达怎样迁移。
- **抽背默写**。点眼睛遮住加分短语，想好后揭晓。每天练满五个不同句式，陪读角色会为你庆祝。
- **离线英语朗读**。点小喇叭听 Windows 本机语音朗读英文范例，再点一次即可停止。
- **考前速查**。卡片获得焦点时按 **Ctrl+F**，可按等级、分类、收藏和中英文关键词查找，单击结果就回到桌角练习。
- **拖拽换看板娘**。将自己的透明 **PNG / WebP** 或动态 **GIF** 拖到卡片上，即可更换趴窗陪读角色。

<p align="center"><img src="assets/demo.gif" width="500" alt="吴耀晖和 Ls 室友趴在桌角，卡片展开后切换双语范例、朗读和抽背"></p>

## 下载与运行

- **Windows x64** 可在本仓库的 **Releases → v0.1.0 → Assets** 下载 `CET-Corner.exe`，双击运行。
- **macOS Apple Silicon（arm64）** 可从源码运行或自行打包。Releases 尚未提供 `CET-Corner-macOS-arm64.zip`。
- **Intel Mac** 暂无专用构建。

以下功能说明以当前源码为准。macOS 使用菜单栏图标控制窗口，默认将设置保存在 `~/.config/CET-Corner/`。离线朗读和开机自启仅支持 Windows。贴桌面模式在 macOS 上的表现可能不同。

### Windows 使用方式

1. 把下载的 `CET-Corner.exe` 放到准备长期使用的文件夹，双击启动。发行版已内置 Python、Qt 和句库。
2. 按 **Win + D** 查看桌面右上角。要让卡片浮在其他窗口上方，右键任务栏通知区域的 **C** 图标，选择 **窗口设置 → 显示模式 → 置顶悬浮**。图标也可能在通知区域的折叠菜单里。

单击托盘图标可以显示或隐藏卡片，右键卡片也能打开同一份菜单。重复启动会唤醒现有卡片。要结束程序，选择 **退出 CET-Corner**。

## 用一个骨架练两个话题

内置 **200 条句式骨架和 400 个原创双语范例**，覆盖万能开头、图画图表、正反观点、原因剖析、举例与论证、影响与利弊、建议与对策、万能结尾。每个板块有 12 条四级和 13 条六级句式。「真题套用」使用常见考题话题来演示迁移方法。四星、五星表示本句库推荐练习的程度。

| 想做什么 | 如何操作 |
| --- | --- |
| 记住骨架 | 默认看 **万能骨架**。铭牌旁标出语法招式，**开 / 论 / 结** 指示适用段落。「考场用法」说明槽位怎么填、动词怎么变。 |
| 看不同话题怎么写 | 点 **真题套用**，再点话题胶囊。英文和中文对照会一起换，方便比较同一结构在两个话题里的用法。 |
| 听英文跟读（Windows） | 单击小喇叭。骨架视图读第一条完整英文范例，范例视图读当前话题。朗读时角色会侧耳倾听，再点一次可停止。 |
| 默背和打卡 | 点操作坞的眼睛遮住加分短语，先默念，再把鼠标移到正文或点 **揭晓**。揭晓或标记 **已掌握** 都可打卡，同一句每天只计一次。第五个不同句式点亮当日目标。 |
| 临时置顶或快速换句 | 悬停后点击右上角的图钉可切换贴桌面和置顶，旁边的刷新图标可直接换一句。 |
| 带走模板、范例或整套笔记 | 单击复制图标可复制当前骨架或所选话题的英文。右键该图标选择 **复制全套**，可带走双语骨架、全部范例、加分短语和用法。 |
| 集中练某一类 | 在 **筛选** 中组合等级和写作分类，或开启 **仅看收藏集**。当前范围内没有收藏时，卡片会提示并暂时展示该范围的其他句子。 |
| 复习或跳过 | 点击 **收藏** 或 **已掌握** 可以标记，再点一次撤销。**换一句** 优先展示尚未掌握、近期没看过的句子。当前范围全部掌握后会进入复习循环。 |
| 移动卡片 | 悬停展开后，按住顶部等级铭牌拖动，靠近屏幕边缘时会吸附。可在 **窗口设置** 锁定位置或重置到右上角。 |
| 看离考试还有几天 | 在 **窗口设置 → 设置考试日期** 选择自己的考试日。关闭倒计时后，右上角显示当天的月日。 |

朗读使用 Windows PowerShell 和系统语音，优先选择已安装的英语语音，找不到可用英语语音时尝试系统默认语音。切换到另一条朗读内容、隐藏卡片或退出应用时会停止。如果朗读失败，卡片会提示检查系统语音或音频输出。

## 考前速查

右键卡片或托盘图标，选择 **浏览全部句式 / 考前速查…**。也可以在卡片上按 **Ctrl+F**。输入句式名、固定短语、中文译文或话题，再组合等级、分类和 **仅看收藏**。例如，搜索「倒装」并选择 CET6，即可集中复习六级倒装句式。单击一行或用方向键选择后按 **Enter**，会把这条句式送回主卡片。速查筛选与每日推荐筛选可以各自设置。

<details>
<summary>查看速查窗口</summary>
<p align="center"><img src="assets/browser.png" width="570" alt="按等级和关键词筛选句式的考前速查窗口"></p>
</details>

## 每日学习记录

连续天数按实际练习的本地日历日计算。昨天练过，今天还没开始时会保留昨天的连续天数。打开软件或只浏览卡片不会增加打卡数。跨过本地午夜，进度归零并重新推荐。同一筛选范围内当天重启会回到当日推荐。

## 选择陪读主题

在 **外观 → 主题** 中可选 **樱花学院**、**星穹夜语**、**漫画分镜** 和 **赛博机能**。新安装默认使用樱花学院。升级时，极简纯白映射到樱花学院，夜幕毛玻璃映射到星穹夜语，暖纸护眼映射到漫画分镜，极客终端映射到赛博机能。

<p align="center"><img src="assets/themes.png" width="950" alt="同一句式在四套主题下的实际界面，展示短语高亮、考试倒计时、朗读按钮和陪读角色"></p>

**外观 → 显示风格** 可切换壁纸浮字和常驻对话框，两种风格都支持悬停学习。Windows 上的浮字会参考背景明暗调整字色。面板底色不透明度和三档字号可独立设置。

## 互动与自定义看板娘

- 当前源码内置 **吴耀晖（`wyh`）** 和 **Ls（`ls`）** 两位室友，各有待机、悬停和庆祝三种立绘。在托盘或菜单栏的 **陪读与动效 → 选择陪读角色** 中点名选择，即使有同名用户素材，应用也会使用对应的内置立绘并记住选择。吴耀晖的立绘里藏着小铁傀儡和红花，双击角色会弹出铁傀儡台词。Ls 使用普通互动。
- 选择 **自动 / 用户素材** 或 **重新读取目录角色** 会重新从用户素材目录挑选。没有可用的用户素材时，优先使用内置 `wyh` 立绘。自动模式下也找不到可用的内置立绘时，会显示可眨眼的猫耳星徽。
- 把本地 **PNG、WebP 或 GIF** 拖到卡片或角色上，即可选用这张图并显示先前隐藏的角色。应用会把图片保存到用户数据目录下的 `mascots/`，并在下次启动时继续使用。也可从 **陪读与动效 → 打开看板娘素材目录** 放入单张图片或 `idle.png`、`hover.png`、`happy.png` 三态素材，再选择 **重新读取目录角色**。
- 点击角色会冒出备考台词。新收藏或掌握一条金句时，角色会以开心表情、弹跳和漫画气泡回应。**陪读与动效** 可以分别开关看板娘、打字机和氛围动效。

## 从源码运行

在含有 `main.py` 的项目根目录运行。使用 64 位 Python 3.10 或更高版本，以下命令以 Python 3.12 为例。只运行应用时，可将 `requirements-dev.txt` 换成 `requirements.txt`，并跳过 pytest。

### Windows（PowerShell）

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe scripts\validate_data.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py
```

日常启动也可以运行 `.\.venv\Scripts\pythonw.exe main.py`。如需随 Windows 登录启动，在 **数据与系统** 中勾选 **开机自启**。移动程序后，在新位置启动并取消、重新勾选该选项，即可更新登录启动路径。

### macOS（Apple Silicon）

使用原生 arm64 的 Python。

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python scripts/validate_data.py
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q
.venv/bin/python main.py
```

<a id="custom-library"></a>

## 添加考研、雅思或自己的例句

1. 在托盘或菜单栏选择 **数据与系统 → 打开用户数据目录**。Windows 上通常是 `%APPDATA%\CET-Corner`，macOS 上默认是 `~/.config/CET-Corner/`。
2. 在该目录新建 UTF-8 编码的 `custom_sentences.json`。将下方完整示例保存到文件中。
3. 选择 **数据与系统 → 重新加载句库**。打开 **筛选 → 等级 → IELTS** 即可查看示例。新出现的等级和分类会自动加入菜单。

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

`id` 是收藏和学习记录使用的稳定标识。同一文件中每条的 `id` 必须唯一，和内置条目同名时会优先使用自定义内容。`highlights` 和 `topics` 为非空字符串数组，高亮短语须精确匹配 `en`。推荐选择骨架和所有范例共有的固定短语。

原有九字段自定义库仍可直接使用。省略 `examples` 时，程序将原有 `en` 和 `zh` 作为一个范例。没有 `template_zh` 时会标明原句译文供参考。可选的 `position` 为 `opening`、`body` 或 `ending`，`score` 为 4 或 5。等级和分类可以自定义。

自定义文件有错误时，卡片会提示原因并继续使用内置库。偏好、收藏、掌握记录和按日去重的打卡记录保存在同目录的 `config.json`。迁移到新电脑时，复制这两个 JSON 文件即可迁移学习数据。

## 维护内置句库

八个分类源文件位于 `data/packs/`。修改源文件后，可在项目根目录重新合并并校验。脚本会检查分类配额、ID、骨架去重、中英槽位、范例是否完整套用骨架，以及高亮是否逐字对应。通过全部检查后才会写入 `data/sentences.json`。

```powershell
.\.venv\Scripts\python.exe scripts\validate_data.py --merge
.\.venv\Scripts\python.exe scripts\validate_data.py
```

在 macOS 上，将上面两行的 Python 路径换成 `.venv/bin/python`。

## 打包和发布

安装开发依赖后，在项目根目录运行对应平台的命令。两种构建均打包内置句库和角色立绘，并排除 Qt WebEngine、Multimedia、Qt Quick 等未使用的模块。

### Windows x64

在 Windows PowerShell 中运行。脚本绘制程序图标，并生成单文件程序 `dist\CET-Corner.exe`。

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\build.ps1
.\dist\CET-Corner.exe
```

### macOS（Apple Silicon）

使用上述 arm64 虚拟环境和新的输出目录。

```bash
build_dir="$(mktemp -d)"
CET_BUILD_PYTHON="$PWD/.venv/bin/python" CET_BUILD_DIR="$build_dir" bash scripts/build-macos.sh
```

应用位于 `$build_dir/dist/CET-Corner.app`。脚本会验证代码签名，构建未配置 Apple Developer 证书签名或公证。

### GitHub Actions

[Build desktop packages](.github/workflows/release.yml) 可手动触发。Windows 和 macOS arm64 两个任务各自校验句库、运行 pytest 并打包，分别将 `CET-Corner.exe` 和包含 `CET-Corner.app` 的 `CET-Corner-macOS-arm64.zip` 上传为该次运行的 Actions 构件。工作流不会自动发布 GitHub Release。

## 许可

项目代码、内置原创句库和随包提供的角色立绘按 [MIT License](LICENSE) 发布。
