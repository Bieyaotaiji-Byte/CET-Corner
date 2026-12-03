<div align="center">

**简体中文** · [English](README_EN.md)

# CET-Corner · 四六级桌角金句

**桌角留一句好英文。三到五分钟，练熟一个骨架，再把它写进自己的作文。**

<img alt="Windows x64" src="https://img.shields.io/badge/Windows-x64-29435C">
<img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-426B83">
<img alt="PySide6" src="https://img.shields.io/badge/Qt-PySide6-39705F">
<img alt="200 条骨架和 400 个双语范例" src="https://img.shields.io/badge/200_条骨架-400_个范例-8D633A">
<a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/License-MIT-725C78"></a>

</div>

<p align="center"><img src="assets/demo.gif" width="720" alt="真实应用中的星页与墨点，以及模板、话题对照、朗读和抽背操作"></p>

CET-Corner 是一个常驻桌面角落的四六级写作练习器。这一版把日常练习收成一条短流程：不用先做大计划，坐下来几分钟，就能走完一次“看懂—比较—回忆—迁移”。

## 三到五分钟，走完一遍

| 步骤 | 做什么 | 为什么 |
| --- | --- | --- |
| 1. 选一个模板 | 打开卡片，先在 **万能骨架** 里挑一句顺眼的句式。铭牌旁标出语法招式，**开 / 论 / 结** 告诉你它适合放在哪一段。 | 先拿走能直接用的结构。 |
| 2. 对比两个话题 | 切到 **真题套用**，点两个话题胶囊，看同一骨架在两种语境里怎么换词。中英文会一起切换。 | 看见表达怎样迁移，而不是背一整篇。 |
| 3. 遮住短语，先回忆 | 点操作坞的眼睛，遮住加分短语。心里补全后，再把鼠标移到正文或点 **揭晓**。 | 把“看过”变成“想得起来”。 |
| 4. 套到自己的新话题 | 单击复制图标带走当前骨架，或右键选择 **复制全套**，把双语骨架、范例、短语和用法一起拿走，换成自己的题目写一遍。 | 从输入走到输出。 |
| 5. 凑满五个不同句式 | 揭晓或标记 **已掌握** 都会记一次练习，同一句每天只计一次。第五个不同句式点亮当日目标，星页或墨点会为你庆祝。 | 一天五个小句，比一次背十页更稳。 |

一句骨架，两个话题，一次回忆，一次改写。桌角这一小会儿，就是这一版的核心。

## 认识星页与墨点

这一版有两位原创虚构的桌角学习搭子：**星页 (Page)** 和 **墨点 (Inkdrop)**。星页喜欢把好句子一页页摊开，墨点习惯把关键词像墨点一样落在纸面上。两位各有 **待机、悬停、庆祝** 三种姿态，只负责在桌角陪你把这一句练完。

- **换角色**：在托盘或菜单栏选择 **陪读与动效 → 选择陪读角色**，应用会记住你的选择。
- **用现成的图**：把本地透明 **PNG / WebP** 或动态 **GIF** 拖到卡片或角色上。应用会把图片保存到用户数据目录的 `mascots/`，下次启动继续使用。
- **做三态素材**：选择 **陪读与动效 → 打开看板娘素材目录**，放入 `idle.png`、`hover.png`、`happy.png` 三张图，再选择 **重新读取目录角色**。
- **自动挑选**：选择 **自动 / 用户素材** 会优先从素材目录里找。没有可用的自定义素材时使用内置立绘；内置立绘也不可用时，会显示可眨眼的猫耳星徽。

新收藏或掌握一条金句时，角色会用开心姿态、弹跳和漫画气泡回应。**陪读与动效** 里可以分别开关看板娘、打字机和氛围动效。两位角色均为原创虚构设计，不基于任何现实人物。

## 下载与平台

**星页与墨点这一版目前请从源码运行。** 旧安装包不包含本文展示的新外观。
**Windows x64** 和 **macOS Apple Silicon（arm64）** 的运行及打包步骤见下文。

以下说明以当前源码为准。已知平台限制：

- 离线朗读与开机自启仅支持 Windows。
- macOS 使用菜单栏图标控制窗口，设置默认保存在 `~/.config/CET-Corner/`；贴桌面模式可能表现不同。
- Intel Mac 暂无专用构建。

### Windows 快速开始

1. 启动应用后，按 **Win + D** 查看桌面右上角。
2. 要让卡片浮在其他窗口上方，右键任务栏通知区域的 **C** 图标，选择 **窗口设置 → 显示模式 → 置顶悬浮**。图标也可能在通知区域的折叠菜单里。

单击托盘图标可以显示或隐藏卡片；右键卡片也能打开同一份菜单。重复启动会唤醒现有卡片，选择 **退出 CET-Corner** 结束程序。

## 卡片上的小动作

| 想做什么 | 如何操作 |
| --- | --- |
| 听英文跟读（Windows） | 单击小喇叭。骨架视图读第一条完整英文范例，范例视图读当前话题；朗读时角色会侧耳倾听，再点一次可停止。 |
| 集中练某一类 | 在 **筛选** 中组合等级和写作分类，或开启 **仅看收藏集**。当前范围内没有收藏时，卡片会提示并暂时展示该范围的其他句子。 |
| 复习或跳过 | 点击 **收藏** 或 **已掌握** 可以标记，再点一次撤销。**换一句** 优先展示尚未掌握、近期没看过的句子；当前范围全部掌握后进入复习循环。 |
| 移动卡片 | 悬停展开后，按住顶部等级铭牌拖动，靠近屏幕边缘时会吸附。可在 **窗口设置** 锁定位置或重置到右上角。 |
| 看离考试还有几天 | 在 **窗口设置 → 设置考试日期** 选择自己的考试日。关闭倒计时后，右上角显示当天的月日。 |

朗读使用 Windows PowerShell 和系统语音，优先选择已安装的英语语音，找不到可用英语语音时尝试系统默认语音。切换朗读内容、隐藏卡片或退出应用时会停止；朗读失败时，卡片会提示检查系统语音或音频输出。

## 考前速查

右键卡片或托盘图标，选择 **浏览全部句式 / 考前速查…**，也可以在卡片上按 **Ctrl+F**。输入句式名、固定短语、中文译文或话题，再组合等级、分类和 **仅看收藏**。例如搜索「倒装」并选择 CET6，就能集中复习六级倒装句式。单击一行或用方向键选择后按 **Enter**，会把这条句式送回主卡片。速查筛选与每日推荐筛选各自独立。

<p align="center"><img src="assets/browser.png" width="760" alt="速查窗口按等级、分类和关键词筛选，主卡片上的陪读角色仍在旁边"></p>

## 四套桌角主题

在 **外观 → 主题** 中可选 **樱花学院**、**星穹夜语**、**漫画分镜** 和 **赛博机能**。新安装默认使用樱花学院，升级时旧主题会自动映射到对应主题。

<p align="center"><img src="assets/themes.png" width="950" alt="同一句式在四套真实主题下的界面，展示短语高亮、考试倒计时、朗读按钮和陪读角色"></p>

**外观 → 显示风格** 可切换壁纸浮字和常驻对话框，两种风格都支持悬停学习。Windows 上的浮字会参考背景明暗调整字色。面板底色不透明度和三档字号可独立设置。

## 每日学习记录

连续天数按实际练习的本地日历日计算。昨天练过、今天还没开始时会保留昨天的连续天数。打开软件或只浏览卡片不会增加打卡数。跨过本地午夜，进度归零并重新推荐；同一筛选范围内当天重启会回到当日推荐。偏好、收藏、掌握记录和按日去重的打卡记录保存在用户数据目录的 `config.json`。

## 从源码运行

在含有 `main.py` 的项目根目录运行。使用 64 位 Python 3.10 或更高版本，以下命令以 Python 3.12 为例。只运行应用时，可将 `requirements-dev.txt` 换成 `requirements.txt`，并跳过 pytest。

<details>
<summary>Windows（PowerShell）</summary>

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe scripts\validate_data.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py
```

日常启动也可以运行 `.\.venv\Scripts\pythonw.exe main.py`。如需随 Windows 登录启动，在 **数据与系统** 中勾选 **开机自启**。移动程序后，在新位置启动并取消、重新勾选该选项，即可更新登录启动路径。

</details>

<details>
<summary>macOS（Apple Silicon）</summary>

使用原生 arm64 的 Python。

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python scripts/validate_data.py
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q
.venv/bin/python main.py
```

</details>

<a id="custom-library"></a>

## 添加考研、雅思或自己的例句

1. 在托盘或菜单栏选择 **数据与系统 → 打开用户数据目录**。Windows 上通常是 `%APPDATA%\CET-Corner`，macOS 上默认是 `~/.config/CET-Corner/`。
2. 在该目录新建 UTF-8 编码的 `custom_sentences.json`。将下方完整示例保存到文件中。
3. 选择 **数据与系统 → 重新加载句库**。打开 **筛选 → 等级 → IELTS** 即可查看示例。新出现的等级和分类会自动加入菜单。

<details>
<summary>完整 JSON 示例</summary>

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

`id` 是收藏和学习记录使用的稳定标识。同一文件中每条的 `id` 必须唯一，和内置条目同名时会优先使用自定义内容。`highlights` 和 `topics` 为非空字符串数组，高亮短语须精确匹配 `en`。推荐选择骨架和所有范例共有的固定短语。

原有九字段自定义库仍可直接使用。省略 `examples` 时，程序会将原有 `en` 和 `zh` 作为一个范例。没有 `template_zh` 时会标明原句译文供参考。可选的 `position` 为 `opening`、`body` 或 `ending`，`score` 为 4 或 5。等级和分类可以自定义。自定义文件有错误时，卡片会提示原因并继续使用内置库。

## 维护与打包

<details>
<summary>维护内置句库</summary>

八个分类源文件位于 `data/packs/`。修改源文件后，可在项目根目录重新合并并校验。脚本会检查分类配额、ID、骨架去重、中英槽位、范例是否完整套用骨架，以及高亮是否逐字对应。通过全部检查后才会写入 `data/sentences.json`。

```powershell
.\.venv\Scripts\python.exe scripts\validate_data.py --merge
.\.venv\Scripts\python.exe scripts\validate_data.py
```

在 macOS 上，将上面两行的 Python 路径换成 `.venv/bin/python`。

</details>

<details>
<summary>Windows x64 打包</summary>

在 Windows PowerShell 中运行。脚本绘制程序图标，并生成单文件程序 `dist\CET-Corner.exe`。构建会打包内置句库和角色立绘，并排除 Qt WebEngine、Multimedia、Qt Quick 等未使用的模块。

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\build.ps1
.\dist\CET-Corner.exe
```

</details>

<details>
<summary>macOS（Apple Silicon）打包与 GitHub Actions</summary>

使用上述 arm64 虚拟环境和新的输出目录。

```bash
build_dir="$(mktemp -d)"
CET_BUILD_PYTHON="$PWD/.venv/bin/python" CET_BUILD_DIR="$build_dir" bash scripts/build-macos.sh
```

应用位于 `$build_dir/dist/CET-Corner.app`。脚本会验证代码签名，构建未配置 Apple Developer 证书签名或公证。

[Build desktop packages](.github/workflows/release.yml) 可手动触发。Windows 和 macOS arm64 两个任务各自校验句库、运行 pytest 并打包，分别将 `CET-Corner.exe` 和包含 `CET-Corner.app` 的 `CET-Corner-macOS-arm64.zip` 上传为该次运行的 Actions 构件。工作流不会自动发布 GitHub Release。

</details>

## 关于此版本与许可

本仓库基于 [jiushu6669/CET-Corner](https://github.com/jiushu6669/CET-Corner) 维护，保留上游署名与 [MIT License](LICENSE)。代码、内置句库和随包角色素材按 MIT 发布；文档按本分支的桌角练习动线重新整理。
