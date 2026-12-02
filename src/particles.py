"""Card silhouettes, print details and lightweight animated flourishes in logical pixels."""

from functools import lru_cache
from math import cos, sin, pi
import re

from PySide6.QtCore import QElapsedTimer, QObject, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient


class Atmosphere(QObject):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.enabled = False
        self._key = None
        self._elapsed = 0.
        self._clock = QElapsedTimer()
        self._burst_clock = QElapsedTimer()
        self.goal = False
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.setInterval(34)  # A little under 30 fps, independently of display refresh.
        self._timer.timeout.connect(self._tick)

    @property
    def burst_progress(self):
        if self._burst_clock.isValid():
            return min(1., self._burst_clock.elapsed() / 820.)
        return None

    def celebrate(self, goal=True):
        if self.enabled:
            self.goal = goal
            self._burst_clock.start()
            if not self._timer.isActive():
                self._timer.start()
            self.changed.emit()

    def _tick(self):
        if self.burst_progress == 1.:
            self._burst_clock.invalidate()
            if self._key == "manga_pop":
                self._timer.stop()
        self.changed.emit()

    @property
    def seconds(self):
        running = self._clock.elapsed() / 1000 if self._clock.isValid() else 0.
        return self._elapsed + running

    def set_active(self, theme, enabled: bool):
        key = theme.key if theme is not None else None
        enabled = bool(enabled and key)
        if (self._key, self.enabled) == (key, enabled):
            return
        self._elapsed = self.seconds if self._key == key else 0.
        self._clock.invalidate()
        self._burst_clock.invalidate()
        self._timer.stop()
        self._key, self.enabled = key, enabled
        if enabled and key != "manga_pop":
            self._clock.start()
            self._timer.start()
        self.changed.emit()


def _ink(value, alpha=1.):
    color = QColor(value)
    color.setAlphaF(max(0., min(alpha, 1.)))
    return color


def _polygon(points):
    first, *rest = points
    path = QPainterPath(QPointF(*first))
    for x, y in rest:
        path.lineTo(x, y)
    path.closeSubpath()
    return path


def card_path(rect, theme):
    """Return the actual visible silhouette, shared by fill, clipping and shadow."""
    if theme.key == "cyber_hud":
        x, y, r, b = rect.left(), rect.top(), rect.right(), rect.bottom()
        cut = min(14., rect.width() * .16, rect.height() * .22)
        return _polygon(((x + cut, y), (r - 2.1*cut, y), (r - 1.75*cut, y + 4),
                         (r - .65*cut, y + 4), (r, y + cut), (r, b - 1.8*cut),
                         (r - 1.8*cut, b), (x + .48*cut, b), (x, b - .48*cut),
                         (x, y + cut)))
    path = QPainterPath()
    radius = 3.5 if theme.key == "manga_pop" else 19.
    path.addRoundedRect(rect, radius, radius)
    return path


def _pen(painter, color, alpha=1., width=1.):
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(_ink(color, alpha), width))


def _line(painter, x, y, end_x, end_y):
    painter.drawLine(QPointF(x, y), QPointF(end_x, end_y))


def _wash(painter, rect, center, radius, color, strength):
    light = QRadialGradient(center, max(1., radius))
    light.setColorAt(0, _ink(color, strength))
    light.setColorAt(.55, _ink(color, strength * .40))
    light.setColorAt(1, _ink(color, 0))
    painter.fillRect(rect, light)


@lru_cache(maxsize=1)
def _petal():
    # Heart-shaped notch at the tip of a single cherry blossom petal.
    path = QPainterPath(QPointF(0, 4.5))
    path.cubicTo(-2.8, 3.1, -5.1, -1.1, -2.4, -4.1)
    path.quadTo(-1.5, -4.7, -.1, -2.9)
    path.quadTo(.9, -5., 2.1, -4.5)
    path.cubicTo(5.2, -3., 3.6, 2.4, 0, 4.5)
    path.closeSubpath()
    return path


# x and starting y are fractions of the card, speed is logical pixels per second.
_PETALS = ((.04, .29, 2.4, .66), (.12, .83, 2.7, .81), (.39, .09, 1.9, .63),
           (.64, .73, 2.4, .68), (.83, .36, 2.2, .91), (.92, .76, 3.1, 1.12),
           (.98, .13, 2.7, .82))


def _blossom_branch(painter, x, y, scale):
    painter.save()
    painter.translate(x, y)
    painter.scale(scale, scale)
    stem = QPainterPath(QPointF(-8, 33))
    stem.cubicTo(14, 28, 34, 8, 76, 3)
    for x1, y1, cx, cy, x2, y2 in ((9,25,14,18,13,12),(25,16,31,18,41,19),
                                        (38,11,45,6,47,0),(51,8,58,13,68,11)):
        stem.moveTo(x1,y1)
        stem.quadTo(cx,cy,x2,y2)
    _pen(painter, "#975276", .31, 1.25)
    painter.drawPath(stem)
    for cx,cy,size in ((13,12,.54),(41,19,.61),(49,2,.48),(68,11,.51),(77,3,.44)):
        painter.save()
        painter.translate(cx,cy)
        painter.scale(size,size)
        for _ in range(5):
            painter.save()
            painter.translate(0,-4)
            painter.fillPath(_petal(), _ink("#C36C90", .34))
            painter.restore()
            painter.rotate(72)
        painter.restore()
    painter.restore()


def _sakura(painter, rect, theme, seconds, enabled):
    w, h = rect.width(), rect.height()
    _wash(painter, rect, QPointF(w * .95, h), w * .65, theme.secondary, .18)
    _wash(painter, rect, QPointF(12, 3), w * .66, "#F2BDD2", .23)
    _blossom_branch(painter, 0, 0, .92)
    _blossom_branch(painter, w, h, -1.12)
    ribbon = _polygon(((w-96, 0), (w-78, 0), (w-83, 13), (w-89, 9), (w-98, 12)))
    painter.fillPath(ribbon, _ink("#D4839F", .40))
    # A notebook's side ruling and tiny registration ticks live in the gutter.
    _pen(painter, theme.secondary, .28, .8)
    _line(painter, 7.5, 18, 7.5, h - 18)
    for y in range(24, int(h) - 15, 15):
        _line(painter, 4, y, 7.5, y)

    # A pale, cropped blossom is printed into the bottom corner of the stationery.
    painter.save()
    painter.translate(w - 5, h - 3)
    painter.rotate(17)
    for _ in range(5):
        painter.save()
        painter.translate(0, -12)
        painter.scale(2.8, 2.8)
        painter.fillPath(_petal(), _ink("#D88DAA", .21))
        painter.restore()
        painter.rotate(72)
    painter.restore()
    if not enabled:
        return
    for index, (x, y, speed, size) in enumerate(_PETALS):
        phase = index * 1.71 + seconds * .24
        painter.save()
        painter.translate(x * w + 5 * sin(phase), (y * h + seconds * speed) % (h + 18) - 9)
        painter.rotate(35 * sin(phase) + index * 27 + seconds * 4.5)
        painter.scale(size * (.84 + .16 * cos(phase)), size)
        painter.fillPath(_petal(), _ink("#BD527F", .25 if index % 2 else .19))
        painter.restore()


@lru_cache(maxsize=1)
def _star():
    path = QPainterPath(QPointF(0, -1))
    path.quadTo(.11, -.12, .76, 0)
    path.quadTo(.11, .12, 0, 1)
    path.quadTo(-.11, .12, -.76, 0)
    path.quadTo(-.11, -.12, 0, -1)
    path.closeSubpath()
    return path


def _glint(painter, x, y, size, color, alpha):
    painter.save()
    painter.translate(x, y)
    painter.scale(size, size)
    painter.fillPath(_star(), _ink(color, alpha))
    painter.restore()


_STARS = ((.035, .44, 3.1), (.15, .10, 2.4), (.33, .83, 2.1), (.52, .055, 3.8),
          (.69, .89, 3.4), (.79, .19, 2.4), (.92, .53, 4.8), (.97, .80, 2.8))


def _astral(painter, rect, theme, seconds, enabled):
    w, h = rect.width(), rect.height()
    _wash(painter, rect, QPointF(w * .87, 0), w * .66, theme.glow, .42)
    for x, y, dx, dy in ((6,6,1,1), (w-6,h-6,-1,-1)):
        _wash(painter, rect, QPointF(x, y), 45, theme.accent, .17)
        _pen(painter, theme.accent, .57, .8)
        _line(painter, x + 9*dx,y, x + 38*dx,y)
        _line(painter, x,y + 9*dy, x,y + 32*dy)
        _glint(painter,x + 6*dx,y + 6*dy,3.5,theme.accent,.85)
    # Foil arcs and an orbiting bead share the same tilted coordinate system.
    painter.save()
    painter.translate(w - 26, -4)
    painter.rotate(-26)
    _pen(painter, theme.accent, .34, .75)
    painter.drawEllipse(QRectF(-86, -30, 172, 60))
    _pen(painter, theme.secondary, .22, .75)
    painter.drawEllipse(QRectF(-102, -36, 204, 72))
    if enabled:
        phase = 2.12 + seconds * .052
        _glint(painter, 86 * cos(phase), 30 * sin(phase), 4.2, theme.accent, .83)
    painter.restore()

    # A tiny fixed constellation anchors the lower left of the night sky.
    points = ((4, h - 19), (15, h - 8), (28, h - 13), (46, h - 4))
    _pen(painter, theme.secondary, .35, .75)
    for a, b in zip(points, points[1:]):
        _line(painter, *a, *b)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_ink(theme.secondary, .65))
    for x, y in points:
        painter.drawEllipse(QPointF(x, y), 1.35, 1.35)
    if enabled:
        for index, (x, y, size) in enumerate(_STARS):
            pulse = .5 + .5 * sin(seconds * .83 + index * 2.1)
            color = theme.secondary if index % 3 else theme.accent
            _glint(painter, x * w, y * h, size * (.8 + .2 * pulse), color, .22 + .33 * pulse)


@lru_cache(maxsize=1)
def _screen_dots():
    """A 45-degree screen fades towards the interior of each printed corner."""
    dots = QPainterPath()
    for row in range(11):
        for column in range(12):
            x = (column + .5 * (row % 2)) * 4.8
            y = row * 2.4
            size = 1.32 * (1 - x / 61 - y / 29)
            if size > .22:
                dots.addEllipse(QPointF(x, y), size, size)
    return dots


def _manga(painter, rect, theme, enabled):
    w, h = rect.width(), rect.height()
    painter.save()
    painter.translate(w, 0)
    painter.scale(-1, 1)
    painter.fillPath(_screen_dots(), _ink(theme.border, .56 if enabled else .22))
    painter.restore()
    painter.save()
    painter.translate(0, h)
    painter.scale(1, -1)
    painter.fillPath(_screen_dots(), _ink(theme.accent, .54 if enabled else .22))
    painter.restore()

    # A die-cut flash in the trim, clear of the quote and action hit areas.
    painter.save()
    painter.translate(w - 25, h - 15)
    painter.rotate(-9)
    flash = _polygon(((-19,-8),(-10,-8),(-8,-11),(-5,-8),(15,-8),(14,-4),
                      (19,-3),(16,1),(17,7),(4,7),(2,10),(-1,7),(-20,7),(-17,2)))
    painter.fillPath(flash.translated(1.6, 2), QColor(theme.border))
    painter.fillPath(flash, _ink(theme.secondary))
    _pen(painter, theme.border, 1., 1.2)
    painter.drawPath(flash)
    font = QFont("Microsoft YaHei UI")
    font.setPixelSize(11)
    font.setWeight(QFont.Weight.Black)
    painter.setFont(font)
    painter.drawText(QRectF(-15,-10,30,20),Qt.AlignmentFlag.AlignCenter,"必背")
    painter.restore()


def _hud(painter, rect, theme, seconds, enabled, sentence):
    w, h = rect.width(), rect.height()
    _wash(painter, rect, QPointF(w, 0), w * .40, theme.glow, .31)
    grid = QPainterPath()
    for x in range(9, int(w), 14):
        grid.moveTo(x, 0)
        grid.lineTo(x, h)
    for y in range(9, int(h), 14):
        grid.moveTo(0, y)
        grid.lineTo(w, y)
    _pen(painter, theme.secondary, .048, .65)
    painter.drawPath(grid)
    for x, y, dx, dy in ((0, 0, 1, 1), (w, 0, -1, 1),
                         (0, h, 1, -1), (w, h, -1, -1)):
        painter.save()
        painter.translate(x, y)
        painter.scale(dx, dy)
        bracket = QPainterPath(QPointF(4, 23))
        bracket.lineTo(4, 15)
        bracket.lineTo(15, 4)
        bracket.lineTo(30, 4)
        _pen(painter, theme.accent, .75, 1.15)
        painter.drawPath(bracket)
        painter.restore()
    for i in range(4):
        x = w - 25 - i * 5
        _pen(painter, theme.secondary, .76 - i * .11, 1.6)
        _line(painter, x, h - 4, x + 2.6, h - 7)
    _pen(painter, theme.secondary, .62, 1.6)
    _line(painter, 34, 4, 46, 4)
    if sentence:
        match = re.fullmatch(r"(cet[46])-([a-z]+)-(\d{3})", sentence.id, re.IGNORECASE)
        if match:
            level, group, number = match.groups()
            serial = f"UNIT.{level.upper()} // {group.upper()}-{int(number):02}"
            font = QFont("Consolas")
            font.setPixelSize(8)
            painter.setFont(font)
            _pen(painter, theme.accent, .72)
            painter.drawText(QPointF(18,h-4), serial)
    if enabled:
        scan_y = (seconds*14) % (h+12) - 6
        scan = QLinearGradient(0,scan_y-6,0,scan_y+1)
        scan.setColorAt(0,_ink(theme.accent,0))
        scan.setColorAt(.85,_ink(theme.accent,.055))
        scan.setColorAt(1,_ink(theme.accent,0))
        painter.fillRect(QRectF(0,scan_y-6,w,7),scan)
        pulse = .5 + .5 * sin(seconds * 1.5)
        center = QPointF(w - 38, 4.5)
        _wash(painter, rect, center, 5, theme.accent, .18 + .23 * pulse)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(_ink(theme.accent, .52 + .46 * pulse))
        painter.drawEllipse(center, 1.6, 1.6)


def _celebration(painter, rect, theme, progress, goal):
    travel = 1 - (1-progress)**2
    alpha = (1-progress)**.7
    width, height = rect.width(), rect.height()
    count = 12 if goal else 6
    for i in range(count):
        side = -1 if i % 2 else 1
        x = width * (.50 + side*(.24+.17*travel)) + 8*sin(i*2.4 + 2*travel)
        y = height - 16 - travel*(26 + (i%6)*9) + 3*cos(i*pi/3)
        color = theme.accent if i%3 else theme.secondary
        if theme.key == "sakura_academy" and i%2:
            painter.save()
            painter.translate(x,y)
            painter.rotate(30*i+55*travel)
            painter.scale(.85,.85)
            painter.fillPath(_petal(), _ink("#C05A85",alpha*.86))
            painter.restore()
        else:
            _glint(painter,x,y,(3+i%3)*(.76+.4*travel),color,alpha)


def paint_card(painter, surface_rect: QRectF, theme, opacity: float, atmosphere, sentence=None):
    """Paint within the card and its 8-DIP shadow margin. Foreground stays untouched."""
    if surface_rect.isEmpty() or opacity <= 0:
        return
    painter.save()
    painter.translate(surface_rect.topLeft())
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    base_opacity = painter.opacity()
    face_opacity = base_opacity * min(1., opacity)
    painter.setOpacity(face_opacity)
    rect = QRectF(0, 0, surface_rect.width(), surface_rect.height())
    path = card_path(rect, theme)
    # Clip the shadow out of the translucent face, including HUD's chamfered corners.
    painter.save()
    exterior = QPainterPath()
    exterior.addRect(rect.adjusted(-8, -8, 8, 8))
    painter.setClipPath(exterior.subtracted(path), Qt.ClipOperation.IntersectClip)
    if theme.key == "manga_pop":
        painter.setOpacity(base_opacity)
        painter.fillPath(path.translated(3.5, 4), QColor(theme.shadow))
    else:
        for spread, density in ((4.5, .035), (3, .048), (1.5, .08), (0, .14)):
            bounds = rect.adjusted(-spread, -spread, spread, spread).translated(0, 2.3)
            painter.fillPath(card_path(bounds, theme), _ink(theme.shadow, density))
    painter.restore()

    fill = QLinearGradient(rect.topLeft(), rect.bottomRight())
    fill.setColorAt(0, QColor(theme.surface))
    fill.setColorAt(1, QColor(theme.surface_end))
    painter.fillPath(path, fill)
    painter.setClipPath(path, Qt.ClipOperation.IntersectClip)
    seconds = atmosphere.seconds if atmosphere else 0.
    enabled = bool(atmosphere and atmosphere.enabled)
    if theme.key == "sakura_academy":
        _sakura(painter, rect, theme, seconds, enabled)
    elif theme.key == "astral_night":
        _astral(painter, rect, theme, seconds, enabled)
    elif theme.key == "manga_pop":
        _manga(painter, rect, theme, enabled)
    else:
        _hud(painter, rect, theme, seconds, enabled, sentence)
    burst = getattr(atmosphere, "burst_progress", None)
    if enabled and burst is not None:
        _celebration(painter, rect, theme, burst, atmosphere.goal)
    # Half the stroke is clipped away, leaving two logical pixels of manga ink.
    if theme.key == "manga_pop":
        painter.setOpacity(base_opacity)
    _pen(painter, theme.border, 1., 4. if theme.key == "manga_pop" else 2.)
    painter.drawPath(path)
    painter.restore()
