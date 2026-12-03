#!/usr/bin/env python3
"""Render the README gallery from the real CET-Corner Qt widgets.

The script never uses the user's profile.  It runs Qt with the offscreen
platform inside a throw-away config directory, feeds the current bundled
sentence library to the real CardWidget and PatternBrowser, and composites
their snapshots with Pillow.

Usage (from the repository root):
    python3 scripts/render_readme.py
    python3 scripts/render_readme.py --scale 1.5 --gif-width 960 --fps 12

Required mascot artwork (supplied separately, 420x420 RGBA PNG):
    assets/mascots/page-idle.png
    assets/mascots/page-hover.png
    assets/mascots/page-happy.png
    assets/mascots/inkdrop-idle.png
    assets/mascots/inkdrop-hover.png
    assets/mascots/inkdrop-happy.png

Requirements: Python 3.10+, PySide6, Pillow, and optionally Noto Sans CJK SC.
No files outside this repository are read; no network access is used.
"""

from __future__ import annotations

import argparse
import os
import random
import sys
from math import ceil
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
MASCOTS = ASSETS / "mascots"

PAGE = ":builtin:page"
INKDROP = ":builtin:inkdrop"
MASCOT_FILES = (
    "page-idle.png",
    "page-hover.png",
    "page-happy.png",
    "inkdrop-idle.png",
    "inkdrop-hover.png",
    "inkdrop-happy.png",
)

# Populated by _load_dependencies() only after the asset check has passed.
QApplication = QImage = QPainter = QFont = QFontDatabase = QFontMetrics = None
QColor = QGuiApplication = QPoint = QRect = Qt = None
Config = CardWidget = PatternBrowser = THEMES = THEME_KEYS = None
Image = ImageDraw = ImageFilter = ImageOps = None
LANCZOS = FLOYD = None

SCALE = 2.0
UI_FAMILY = None


def _parse_args(argv):
    parser = argparse.ArgumentParser(description="Render README media from the real Qt app.")
    parser.add_argument(
        "--scale", type=float, default=2.0,
        help="explicit Qt raster scale between 1.0 and 2.0 (default: 2.0)",
    )
    parser.add_argument(
        "--gif-width", type=int, default=960,
        help="final GIF width in pixels, before palette reduction (default: 960)",
    )
    parser.add_argument(
        "--fps", type=int, default=12,
        help="frame rate used for expansion and cross-fade animations (default: 12)",
    )
    args = parser.parse_args(argv)
    if not 1.0 <= args.scale <= 2.0:
        parser.error("--scale must be between 1.0 and 2.0")
    if args.gif_width < 480:
        parser.error("--gif-width must be at least 480")
    if not 8 <= args.fps <= 24:
        parser.error("--fps must be between 8 and 24")
    return args


def _missing_mascots():
    return [name for name in MASCOT_FILES if not (MASCOTS / name).is_file()]


def _load_dependencies():
    global QApplication, QImage, QPainter, QFont, QFontDatabase, QFontMetrics
    global QColor, QGuiApplication, QPoint, QRect, Qt
    global Config, CardWidget, PatternBrowser, THEMES, THEME_KEYS
    global Image, ImageDraw, ImageFilter, ImageOps, LANCZOS, FLOYD

    from PIL import Image as _Image
    from PIL import ImageDraw as _ImageDraw
    from PIL import ImageFilter as _ImageFilter
    from PIL import ImageOps as _ImageOps
    from PySide6.QtCore import QPoint as _QPoint
    from PySide6.QtCore import QRect as _QRect
    from PySide6.QtCore import Qt as _Qt
    from PySide6.QtGui import QColor as _QColor
    from PySide6.QtGui import QFont as _QFont
    from PySide6.QtGui import QFontDatabase as _QFontDatabase
    from PySide6.QtGui import QFontMetrics as _QFontMetrics
    from PySide6.QtGui import QGuiApplication as _QGuiApplication
    from PySide6.QtGui import QImage as _QImage
    from PySide6.QtGui import QPainter as _QPainter
    from PySide6.QtWidgets import QApplication as _QApplication

    Image, ImageDraw, ImageFilter, ImageOps = _Image, _ImageDraw, _ImageFilter, _ImageOps
    QApplication, QImage, QPainter = _QApplication, _QImage, _QPainter
    QFont, QFontDatabase, QFontMetrics = _QFont, _QFontDatabase, _QFontMetrics
    QColor, QGuiApplication, QPoint, QRect, Qt = _QColor, _QGuiApplication, _QPoint, _QRect, _Qt
    resampling = getattr(Image, "Resampling", Image)
    LANCZOS = resampling.LANCZOS
    FLOYD = getattr(Image, "Dither", Image).FLOYDSTEINBERG

    sys.path.insert(0, str(ROOT))
    from src.browser import PatternBrowser as _PatternBrowser
    from src.config import THEME_KEYS as _THEME_KEYS
    from src.config import Config as _Config
    from src.themes import THEMES as _THEMES
    from src.widget import CardWidget as _CardWidget

    PatternBrowser, Config, CardWidget = _PatternBrowser, _Config, _CardWidget
    THEMES, THEME_KEYS = _THEMES, _THEME_KEYS


def _configure_environment(scale, profile):
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    os.environ["QT_SCALE_FACTOR"] = f"{scale:g}"
    os.environ["QT_SCALE_FACTOR_ROUNDING_POLICY"] = "PassThrough"
    os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"
    # Keep every writable app path inside the temporary profile.  In
    # particular, paths.user_data_dir() must never see the real APPDATA or
    # XDG_CONFIG_HOME values.
    profile = str(Path(profile))
    os.environ["APPDATA"] = profile
    os.environ["LOCALAPPDATA"] = profile
    os.environ["XDG_CONFIG_HOME"] = profile
    os.environ["XDG_CACHE_HOME"] = str(Path(profile) / "cache")
    os.environ["XDG_DATA_HOME"] = str(Path(profile) / "data")


def _configure_fonts(app):
    global UI_FAMILY
    families = set(QFontDatabase.families())
    UI_FAMILY = next(
        (name for name in (
            "Noto Sans CJK SC",
            "Noto Sans CJK JP",
            "Noto Sans SC",
            "Noto Sans CJK TC",
        ) if name in families),
        None,
    )
    if UI_FAMILY:
        QFont.insertSubstitutions("Microsoft YaHei UI", [UI_FAMILY])
        QFont.insertSubstitutions("Segoe UI", [UI_FAMILY])
        app.setFont(QFont(UI_FAMILY))


def _qimage_to_pil(image):
    image = image.convertToFormat(QImage.Format.Format_RGBA8888)
    width, height = image.width(), image.height()
    stride = image.bytesPerLine()
    data = image.constBits().tobytes()
    return Image.frombuffer("RGBA", (width, height), data, "raw", "RGBA", stride, 1).copy()


def _grab(widget):
    return _qimage_to_pil(widget.grab().toImage())


def _caption(text, pixel_size, color, bold=False):
    font = QFont()
    if UI_FAMILY:
        font.setFamilies([UI_FAMILY])
    else:
        font.setFamilies(["Noto Sans CJK SC", "Microsoft YaHei UI", "Segoe UI", "sans-serif"])
    font.setPixelSize(max(1, round(pixel_size)))
    font.setWeight(QFont.Weight.DemiBold if bold else QFont.Weight.Normal)
    metrics = QFontMetrics(font)
    width = max(1, metrics.horizontalAdvance(text) + 2)
    height = max(1, metrics.height() + 2)
    image = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    painter.setFont(font)
    painter.setPen(QColor(color))
    painter.drawText(
        image.rect(),
        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
        text,
    )
    painter.end()
    return _qimage_to_pil(image)


def _soft_background(width, height, seed):
    generator = Image.linear_gradient("L").resize((width, height), LANCZOS)
    base = ImageOps.colorize(
        generator,
        black=(247, 249, 253),
        white=(226, 235, 246),
    ).convert("RGBA")
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    rng = random.Random(seed)
    palette = (
        (247, 216, 232, 105),
        (211, 231, 249, 100),
        (229, 220, 247, 85),
        (255, 242, 211, 72),
    )
    for index, color in enumerate(palette):
        radius = rng.uniform(.17, .31) * min(width, height)
        cx = rng.uniform(-.08, 1.08) * width
        cy = rng.uniform(-.08, 1.08) * height
        draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=color)
    overlay = overlay.filter(ImageFilter.GaussianBlur(max(2, round(min(width, height) * .075))))
    base.alpha_composite(overlay)
    return base


def _drop_shadow(canvas, image, x, y, blur, opacity):
    alpha = image.getchannel("A").point(lambda value: round(value * opacity))
    shadow = Image.new("RGBA", image.size, (26, 35, 51, 0))
    shadow.putalpha(alpha)
    shadow = shadow.filter(ImageFilter.GaussianBlur(max(1, round(blur))))
    canvas.alpha_composite(shadow, (max(0, x + round(4 * SCALE)), max(0, y + round(9 * SCALE))))


def _paste(canvas, image, x, y, width, height, shadow=True):
    target = (max(1, round(width * SCALE)), max(1, round(height * SCALE)))
    if image.size != target:
        image = image.resize(target, LANCZOS)
    px, py = round(x * SCALE), round(y * SCALE)
    if shadow:
        _drop_shadow(canvas, image, px, py, 15 * SCALE, .24)
    canvas.alpha_composite(image, (px, py))


def _snapshot(card):
    return _grab(card), card.width(), card.height()


def _stop_interaction(card):
    for timer in (
        card._hover_watch,
        card._enter_timer,
        card._leave_timer,
        card._popup_timer,
        card._wallpaper_watch,
        card._sample_after_move,
        card._toast_timer,
        card._mascot._timer,
    ):
        timer.stop()


def _pose(card, state):
    pet = card._mascot
    pet._speaking = False
    pet._pointer_inside = False
    pet._hovered = state == "hover"
    pet._feedback_pose = "happy"
    pet._hop_since = monotonic() if state == "happy" else None
    pet._bubble_since = None
    pet._started = monotonic()
    pet._bubble.hide()
    pet._show_pose()
    pet._timer.stop()


def _settle(card):
    for animation in (card._animation, card._entrance, card._quote_animation, card._unmask):
        animation.stop()
    card._height_origin = None
    card._english.set_entrance(1.)
    card._english.set_typewriter_progress(1.)
    if card.recall_enabled:
        card._english.set_answer_progress(1. if card.answer_revealed else 0.)
    else:
        card._english.set_answer_progress(1.)
    card._set_progress(1. if card._expanded else 0.)
    card._countdown.hide()
    card._toast.hide()


def _instant_expand(card, expanded):
    card._animation.stop()
    card._expanded = bool(expanded)
    card._set_progress(1. if expanded else 0.)
    card._countdown.hide()
    card._toast.hide()


def _make_card(sentence, theme_key, mascot, *, expanded=True, font_size="medium",
               view="template", example=0, recall=False, reveal=False, pose="idle"):
    card = CardWidget(Config(
        theme=theme_key,
        mascot_file=mascot,
        show_mascot=True,
        surface_style="card",
        window_mode="desktop",
        locked=True,
        opacity=100,
        font_size=font_size,
        show_countdown=False,
        typewriter_enabled=False,
        particles_enabled=False,
    ))
    card.set_sentence(sentence)
    card.show()
    QApplication.instance().processEvents()
    _stop_interaction(card)
    _instant_expand(card, expanded)
    if view == "example":
        card.set_view_mode("example")
        if example:
            card.select_example(example)
    if recall:
        card.set_recall_enabled(True)
        if reveal:
            card.reveal_answer()
    _settle(card)
    _pose(card, pose)
    QApplication.instance().processEvents()
    return card


def _sentence_named(library, category=None, level=None, fallback=0):
    for sentence in library:
        if (category is None or sentence.category == category) and (
                level is None or sentence.level == level):
            return sentence
    return library[fallback]


def _render_demo(library, gif_width, fps):
    canvas_width, canvas_height = 1000, 780
    background = _soft_background(
        round(canvas_width * SCALE), round(canvas_height * SCALE), 17)

    main_sentence = library[0]
    second_sentence = next(
        (s for s in library if s.id != main_sentence.id and s.category == main_sentence.category),
        library[1],
    )
    companion_sentence = _sentence_named(library, category="影响与利弊", level="CET4", fallback=1)

    main = _make_card(
        main_sentence, "sakura_academy", PAGE, expanded=False,
        font_size="large", pose="idle",
    )
    # Give the real entrance animation a little more room in the GIF than the
    # 160 ms desktop default so view changes remain legible at 12 fps.
    main._entrance.setDuration(360)
    companion = _make_card(
        companion_sentence, "astral_night", INKDROP, expanded=True,
        font_size="medium", view="example", pose="idle",
    )

    main_x, main_y = 42, 42
    companion_width = 320
    companion_height = companion.height() * companion_width / companion.width()
    companion_x = canvas_width - 40 - companion_width
    companion_y = canvas_height - 36 - companion_height

    frames, durations = [], []
    previous_bytes = None

    def fit_frame(frame):
        if frame.width <= gif_width:
            return frame
        height = round(frame.height * gif_width / frame.width)
        return frame.resize((gif_width, height), LANCZOS)

    def add(frame, milliseconds):
        nonlocal previous_bytes
        frame = fit_frame(frame).convert("RGB")
        payload = frame.tobytes()
        if frames and payload == previous_bytes:
            durations[-1] += milliseconds
            return
        frames.append(frame)
        durations.append(int(milliseconds))
        previous_bytes = payload

    def compose(main_snapshot, companion_snapshot):
        frame = background.copy()
        _paste(frame, main_snapshot[0], main_x, main_y,
               main_snapshot[1], main_snapshot[2])
        _paste(frame, companion_snapshot[0], companion_x, companion_y,
               companion_width, companion_height)
        return frame

    def transition(first, second, milliseconds):
        steps = max(3, round(milliseconds * fps / 1000))
        step_ms = max(1, milliseconds // steps)
        for index in range(1, steps + 1):
            blend = Image.blend(first, second, index / steps)
            add(blend, step_ms)

    def add_entrance():
        # The card has already swapped its text and started _entrance. Sampling
        # that real animation avoids double-exposing two different sentences.
        duration = main._entrance.duration()
        main._entrance.stop()
        steps = max(4, round(duration * fps / 1000))
        step_ms = max(1, duration // steps)
        for index in range(1, steps + 1):
            main._entrance.setCurrentTime(round(duration * index / steps))
            QApplication.instance().processEvents()
            _pose(main, "happy")
            current = _snapshot(main)
            add(compose(current, companion_happy), step_ms)
        main._entrance.stop()
        _settle(main)
        _pose(main, "happy")
        QApplication.instance().processEvents()
        return _snapshot(main)

    compact = _snapshot(main)
    companion_idle = _snapshot(companion)
    _pose(companion, "happy")
    QApplication.instance().processEvents()
    companion_happy = _snapshot(companion)
    _pose(companion, "idle")
    QApplication.instance().processEvents()

    add(compose(compact, companion_idle), 900)

    # Real CardWidget height animation: drive its QVariantAnimation by hand so
    # the GIF contains the same compact-to-expanded geometry the app uses.
    _pose(main, "hover")
    main._expanded = True
    main._animation.stop()
    main._animation.setDuration(560)
    main._animation.setStartValue(0.)
    main._animation.setEndValue(1.)
    main._animation.setCurrentTime(0)
    expansion_steps = max(6, round(560 * fps / 1000))
    expansion_frame_ms = max(1, 560 // expansion_steps)
    template = None
    for index in range(1, expansion_steps + 1):
        main._animation.setCurrentTime(round(560 * index / expansion_steps))
        QApplication.instance().processEvents()
        template = _snapshot(main)
        add(compose(template, companion_idle), expansion_frame_ms)
    main._animation.stop()
    main._set_progress(1.)
    _settle(main)
    template = _snapshot(main)
    add(compose(template, companion_idle), 1000)

    main.set_view_mode("example")
    example_zero = add_entrance()
    add(compose(example_zero, companion_happy), 700)

    main.select_example(1)
    example_one = add_entrance()
    add(compose(example_one, companion_happy), 900)

    main.set_recall_enabled(True)
    _settle(main)
    _pose(main, "happy")
    QApplication.instance().processEvents()
    concealed = _snapshot(main)
    transition(
        compose(example_one, companion_happy),
        compose(concealed, companion_happy),
        300,
    )
    add(compose(concealed, companion_happy), 850)

    main.reveal_answer()
    main._unmask.stop()
    reveal_duration = main._unmask.duration()
    reveal_steps = max(5, round(reveal_duration * fps / 1000))
    reveal_frame_ms = max(1, reveal_duration // reveal_steps)
    revealed = concealed
    for index in range(1, reveal_steps + 1):
        main._unmask.setCurrentTime(round(reveal_duration * index / reveal_steps))
        QApplication.instance().processEvents()
        _pose(main, "happy")
        revealed = _snapshot(main)
        add(compose(revealed, companion_happy), reveal_frame_ms)
    _settle(main)
    revealed = _snapshot(main)
    add(compose(revealed, companion_happy), 1100)

    main.set_recall_enabled(False)
    main.set_sentence(second_sentence)
    main.set_view_mode("example")
    final = add_entrance()
    add(compose(final, companion_happy), 900)

    main.close()
    companion.close()
    QApplication.instance().processEvents()

    _save_gif(frames, durations, ASSETS / "demo.gif")
    return frames[0].size, sum(durations) / 1000, len(frames)


def _save_gif(frames, durations, path):
    if not frames:
        raise RuntimeError("no GIF frames were captured")
    width, height = frames[0].size
    count = min(12, len(frames))
    indices = [round(i * (len(frames) - 1) / max(1, count - 1)) for i in range(count)]
    thumb_width = max(1, width // 4)
    thumb_height = max(1, height // 4)
    columns = 4
    rows = ceil(count / columns)
    sheet = Image.new("RGB", (thumb_width * columns, thumb_height * rows), (255, 255, 255))
    for position, index in enumerate(indices):
        thumb = frames[index].resize((thumb_width, thumb_height), LANCZOS)
        sheet.paste(thumb, ((position % columns) * thumb_width,
                            (position // columns) * thumb_height))
    palette = sheet.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    paletted = [frame.quantize(palette=palette, dither=FLOYD) for frame in frames]
    paletted[0].save(
        path,
        save_all=True,
        append_images=paletted[1:],
        duration=durations,
        loop=0,
        optimize=True,
        disposal=2,
    )


def _render_browser(library):
    canvas_width, canvas_height = 1120, 800
    background = _soft_background(
        round(canvas_width * SCALE), round(canvas_height * SCALE), 41)

    browser = PatternBrowser()
    browser.resize(640, 690)
    browser.set_theme(THEMES["sakura_academy"])
    browser.set_library(library, [])
    browser.show()
    QApplication.instance().processEvents()
    browser.resize(640, 690)
    browser.move(0, 0)
    QApplication.instance().processEvents()

    probe = library[0]
    query = probe.examples[0].topic[:2] or probe.examples[0].topic
    level = probe.level
    category = probe.category
    if not browser.index.find(query, level, category):
        query, level, category = probe.pattern_name[:2], None, None
    if not browser.index.find(query, level, category):
        query, level, category = "", None, None
    browser.search.setText(query)
    browser.level.setCurrentIndex(max(0, browser.level.findData(level)))
    browser.category.setCurrentIndex(max(0, browser.category.findData(category)))
    QApplication.instance().processEvents()
    if browser.results.count():
        browser.results.setCurrentRow(0)
    QApplication.instance().processEvents()

    browser_snapshot = _grab(browser)
    browser_width, browser_height = browser.width(), browser.height()
    result_sentence = browser.index.find(query, level, category)[0] if browser.index.find(
        query, level, category) else probe
    browser.close()
    QApplication.instance().processEvents()

    mini = _make_card(
        result_sentence, "astral_night", INKDROP, expanded=True,
        font_size="medium", view="example", pose="happy",
    )
    mini_width = 310
    mini_height = mini.height() * mini_width / mini.width()
    mini_snapshot = _snapshot(mini)
    mini.close()
    QApplication.instance().processEvents()

    browser_x, browser_y = 62, 54
    mini_x = canvas_width - 58 - mini_width
    mini_y = (canvas_height - mini_height) / 2
    _paste(background, browser_snapshot, browser_x, browser_y,
           browser_width, browser_height)
    _paste(background, mini_snapshot[0], mini_x, mini_y, mini_width, mini_height)
    path = ASSETS / "browser.png"
    background.convert("RGB").save(path, optimize=True, compress_level=9)
    return background.size


def _render_themes(library):
    margin, gap = 66, 50
    card_width = 430
    cards = []
    for index, key in enumerate(THEME_KEYS):
        theme = THEMES[key]
        mascot = PAGE if index % 2 == 0 else INKDROP
        pose = "idle" if index % 2 == 0 else "happy"
        card = _make_card(
            library[0], key, mascot, expanded=True,
            font_size="large", pose=pose,
        )
        card_height = card.height() * card_width / card.width()
        snapshot = _snapshot(card)
        card.close()
        QApplication.instance().processEvents()
        cards.append((theme, snapshot, card_height))

    label_height = 26
    cell_height = label_height + 14 + max(card_height for _, _, card_height in cards)
    canvas_width = margin * 2 + gap + card_width * 2
    canvas_height = margin * 2 + gap + cell_height * 2
    background = _soft_background(
        round(canvas_width * SCALE), round(canvas_height * SCALE), 73)

    column_width = card_width + gap
    for index, (theme, snapshot, card_height) in enumerate(cards):
        row, column = divmod(index, 2)
        cell_x = margin + column * (card_width + gap)
        cell_y = margin + row * (cell_height + gap)
        accent = tuple(bytes.fromhex(theme.accent[1:]))
        dot = max(4, round(5 * SCALE))
        dot_y = cell_y + label_height / 2
        ImageDraw.Draw(background).rounded_rectangle(
            (round(cell_x * SCALE), round((dot_y - 5) * SCALE),
             round(cell_x * SCALE) + dot, round((dot_y + 5) * SCALE)),
            radius=dot // 2,
            fill=accent + (255,),
        )
        label = _caption(
            f"{theme.name}   {theme.key}",
            round(18 * SCALE),
            "#28364D",
            bold=True,
        )
        _paste(background, label, cell_x + 18, cell_y, label.width / SCALE,
               label.height / SCALE, shadow=False)
        _paste(background, snapshot[0], cell_x, cell_y + label_height + 14,
               card_width, card_height)

    path = ASSETS / "themes.png"
    background.convert("RGB").save(path, optimize=True, compress_level=9)
    return background.size


class _CaptureScreen:
    """A generous logical screen so offscreen scaling never narrows the card."""

    def __init__(self, width, height):
        self._area = QRect(0, 0, width, height)

    def availableGeometry(self):
        return QRect(self._area)

    def geometry(self):
        return QRect(self._area)


def _render_all(args):
    global SCALE
    SCALE = args.scale
    ASSETS.mkdir(parents=True, exist_ok=True)

    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName("CET-Corner README capture")
    app.setQuitOnLastWindowClosed(False)
    _configure_fonts(app)

    from src.data_loader import read_library
    from src.paths import bundled_data_path

    library = read_library(bundled_data_path(), builtin=True)
    if not library:
        raise RuntimeError("the bundled sentence library is empty")

    original_screen = CardWidget._screen
    original_top_right = CardWidget._top_right
    screen = _CaptureScreen(4000, 4000)
    CardWidget._screen = lambda self: screen
    CardWidget._top_right = lambda self: QPoint(0, 0)
    try:
        demo_size, demo_seconds, demo_frames = _render_demo(
            library, args.gif_width, args.fps)
        browser_size = _render_browser(library)
        themes_size = _render_themes(library)
    finally:
        CardWidget._screen = original_screen
        CardWidget._top_right = original_top_right

    print(
        f"wrote {ASSETS / 'demo.gif'} "
        f"({demo_size[0]}x{demo_size[1]}, {demo_seconds:.1f}s, {demo_frames} frames)"
    )
    print(f"wrote {ASSETS / 'browser.png'} ({browser_size[0]}x{browser_size[1]})")
    print(f"wrote {ASSETS / 'themes.png'} ({themes_size[0]}x{themes_size[1]})")
    return 0


def main(argv=None):
    args = _parse_args(argv)
    missing = _missing_mascots()
    if missing:
        print("Mascot artwork is not present yet; skipping the final render.")
        print(f"Expected these files under {MASCOTS}:")
        for name in missing:
            print(f"  {name}")
        return 0

    try:
        _load_dependencies()
    except ImportError as exc:
        print(f"Missing render dependency: {exc}", file=sys.stderr)
        print("Install PySide6 and Pillow, then run this script again.", file=sys.stderr)
        return 1

    from PIL import Image as _Image

    for name in MASCOT_FILES:
        path = MASCOTS / name
        try:
            with _Image.open(path) as image:
                if image.size != (420, 420):
                    raise RuntimeError(
                        f"{path.name} must be 420x420, found {image.size[0]}x{image.size[1]}")
                image.verify()
        except (OSError, ValueError) as exc:
            raise SystemExit(f"cannot read mascot artwork {path}: {exc}") from exc

    with TemporaryDirectory(prefix="cet-corner-readme-") as profile:
        _configure_environment(args.scale, profile)
        return _render_all(args)


if __name__ == "__main__":
    raise SystemExit(main())
