#!/usr/bin/env python3
from math import cos, radians, sin
from pathlib import Path
from xml.etree import ElementTree as ET

W = H = 420
NAVY = "#18213d"
WHITE = "#fffdf7"
CREAM = "#fff2d4"
CREAM_LIGHT = "#fff9e9"
CREAM_SHADE = "#efd5aa"
HONEY = "#e9aa4a"
HONEY_LIGHT = "#f7c86d"
HONEY_DARK = "#c98632"
BLUE = "#4d8bd8"
BLUE_LIGHT = "#7fb8ef"
BLUE_DARK = "#2e5fa8"
VIOLET = "#8b67da"
VIOLET_LIGHT = "#c0a8f4"
VIOLET_DARK = "#6847b6"
CORAL = "#ef7d72"
CORAL_LIGHT = "#ffa092"
CORAL_DARK = "#c45560"
ROSE = "#e59aae"

OUT = Path(__file__).resolve().parents[1] / "build" / "mascot-svg"


def p(d, fill, stroke_color=NAVY, sw=8.0, opacity=None, extra=""):
    bits = [f'd="{d}"', f'fill="{fill}"']
    if stroke_color:
        bits.extend([
            f'stroke="{stroke_color}"',
            f'stroke-width="{sw}"',
            'stroke-linejoin="round"',
            'stroke-linecap="round"',
        ])
    if opacity is not None:
        bits.append(f'opacity="{opacity}"')
    if extra:
        bits.append(extra)
    return "<path " + " ".join(bits) + "/>"


def line(d, color, sw=3.0, opacity=None, extra=""):
    return p(d, "none", color, sw, opacity=opacity, extra=extra)


def ellipse(cx, cy, rx, ry, fill, opacity=None, extra=""):
    bits = [f'cx="{cx}"', f'cy="{cy}"', f'rx="{rx}"', f'ry="{ry}"', f'fill="{fill}"']
    if opacity is not None:
        bits.append(f'opacity="{opacity}"')
    if extra:
        bits.append(extra)
    return "<ellipse " + " ".join(bits) + "/>"


def circle(cx, cy, r, fill, opacity=None, extra=""):
    bits = [f'cx="{cx}"', f'cy="{cy}"', f'r="{r}"', f'fill="{fill}"']
    if opacity is not None:
        bits.append(f'opacity="{opacity}"')
    if extra:
        bits.append(extra)
    return "<circle " + " ".join(bits) + "/>"


def smooth_closed(points, tension=0.82):
    n = len(points)
    parts = [f"M {points[0][0]:.2f} {points[0][1]:.2f}"]
    for i in range(n):
        p0 = points[(i - 1) % n]
        p1 = points[i]
        p2 = points[(i + 1) % n]
        p3 = points[(i + 2) % n]
        c1 = (
            p1[0] + (p2[0] - p0[0]) * tension / 6.0,
            p1[1] + (p2[1] - p0[1]) * tension / 6.0,
        )
        c2 = (
            p2[0] - (p3[0] - p1[0]) * tension / 6.0,
            p2[1] - (p3[1] - p1[1]) * tension / 6.0,
        )
        parts.append(
            f"C {c1[0]:.2f} {c1[1]:.2f} {c2[0]:.2f} {c2[1]:.2f} {p2[0]:.2f} {p2[1]:.2f}"
        )
    parts.append("Z")
    return " ".join(parts)


def star_points(cx, cy, outer, inner, rotation=-90):
    result = []
    for i in range(5):
        a = radians(rotation + i * 72)
        result.append((cx + outer * cos(a), cy + outer * sin(a)))
        b = radians(rotation + i * 72 + 36)
        result.append((cx + inner * cos(b), cy + inner * sin(b)))
    return result


def five_star(cx, cy, r, fill, sw=3.4, rotation=-90, opacity=None):
    points = []
    for i in range(5):
        a = radians(rotation + i * 72)
        points.append((cx + r * cos(a), cy + r * sin(a)))
        b = radians(rotation + i * 72 + 36)
        points.append((cx + r * 0.46 * cos(b), cy + r * 0.46 * sin(b)))
    d = "M " + " L ".join(f"{x:.2f} {y:.2f}" for x, y in points) + " Z"
    return p(d, fill, NAVY, sw, opacity=opacity)


def sparkle(cx, cy, r, fill, sw=2.8, rotation=0):
    q = r * 0.18
    d = (
        f"M {cx} {cy-r} Q {cx+q} {cy-q} {cx+r} {cy} "
        f"Q {cx+q} {cy+q} {cx} {cy+r} Q {cx-q} {cy+q} {cx-r} {cy} "
        f"Q {cx-q} {cy-q} {cx} {cy-r} Z"
    )
    return f'<g transform="rotate({rotation} {cx} {cy})">' + p(d, fill, NAVY, sw) + "</g>"


def svg_document(defs, content):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">\n'
        f"<defs>{defs}</defs>\n"
        + "\n".join(content)
        + "\n</svg>\n"
    )


def shelf():
    return [
        ellipse(210, 381, 168, 22, "#b79e7d", opacity=0.25),
        p(
            "M42 359 C42 352 48 348 58 348 H362 C372 348 378 352 378 359 "
            "V378 C378 389 369 396 357 396 H63 C51 396 42 389 42 378 Z",
            "#e7d4b8",
            NAVY,
            7,
        ),
        p(
            "M34 351 C34 345 39 342 47 342 H373 C381 342 386 345 386 351 "
            "V360 C386 365 381 368 373 368 H47 C39 368 34 365 34 360 Z",
            "#fbf2e2",
            NAVY,
            7,
        ),
        line("M45 354 H375", "#fff9ed", 4, opacity=0.9),
        p(
            "M44 369 H376 C370 374 360 377 346 377 H74 C60 377 50 374 44 369 Z",
            "#cdb697",
            None,
            0,
            opacity=0.55,
        ),
        line("M58 386 H362", "#d4bd9e", 2.5, opacity=0.8),
    ]


def perched_paw(x, fill, shade, highlight, toe):
    body = (
        f"M {x+28} 352 C {x+27} 343 {x+34} 337 {x+45} 337 "
        f"C {x+50} 331 {x+59} 331 {x+64} 337 "
        f"C {x+73} 338 {x+79} 344 {x+79} 353 L {x+79} 360 "
        f"C {x+79} 370 {x+69} 376 {x+54} 376 "
        f"C {x+39} 376 {x+28} 369 {x+28} 352 Z"
    )
    shade_shape = (
        f"M {x+33} 358 C {x+39} 369 {x+69} 370 {x+75} 357 L {x+75} 361 "
        f"C {x+75} 369 {x+66} 372 {x+54} 372 C {x+42} 372 {x+34} 367 {x+33} 358 Z"
    )
    return [
        p(body, fill, NAVY, 7),
        p(shade_shape, shade, None, 0, opacity=0.32),
        ellipse(x + 54, 343, 9, 3.5, highlight, opacity=0.55),
        line(
            f"M {x+50} 339 C {x+51} 345 {x+51} 350 {x+50} 353",
            toe,
            2.6,
            opacity=0.72,
        ),
        line(
            f"M {x+64} 339 C {x+63} 345 {x+62} 350 {x+63} 353",
            toe,
            2.6,
            opacity=0.72,
        ),
    ]


PAGE_STAR = smooth_closed(star_points(210, 165, 130, 64), 0.82)
PAGE_BOOK = (
    "M113 292 C113 279 122 270 136 270 L203 283 C207 284 213 284 217 283 "
    "L284 270 C298 270 307 279 307 292 L310 340 C311 356 300 364 285 364 "
    "L135 364 C120 364 109 356 110 340 Z"
)
PAGE_LEFT = (
    "M119 293 C123 281 132 276 145 277 L204 289 L204 353 L133 353 "
    "C122 353 116 348 116 338 Z"
)
PAGE_RIGHT = (
    "M301 293 C297 281 288 276 275 277 L216 289 L216 353 L287 353 "
    "C298 353 304 348 304 338 Z"
)
PAGE_RIBBON = (
    "M226 335 C232 333 239 336 240 342 L244 380 L234 373 L224 382 "
    "L220 342 C219 338 221 336 226 335 Z"
)


def page_book():
    return [
        '<g id="page-book">',
        p(PAGE_BOOK, HONEY, NAVY, 8),
        p(PAGE_LEFT, CREAM_LIGHT, NAVY, 5),
        p(PAGE_RIGHT, CREAM_LIGHT, NAVY, 5),
        p(
            "M205 288 C208 288 212 288 215 288 L215 353 L205 353 Z",
            HONEY_DARK,
            NAVY,
            4,
        ),
        p(
            "M122 291 C139 281 169 283 201 289 L201 297 C169 291 141 289 121 299 Z",
            WHITE,
            None,
            0,
            opacity=0.7,
        ),
        p(
            "M298 291 C281 281 251 283 219 289 L219 297 C251 291 279 289 299 299 Z",
            WHITE,
            None,
            0,
            opacity=0.55,
        ),
        p(
            "M127 305 C139 313 155 321 198 324 L198 330 C153 327 136 319 123 310 Z",
            CREAM_SHADE,
            None,
            0,
            opacity=0.62,
        ),
        p(
            "M293 305 C281 313 265 321 222 324 L222 330 C267 327 284 319 297 310 Z",
            CREAM_SHADE,
            None,
            0,
            opacity=0.5,
        ),
        line("M126 346 C146 350 176 351 199 349", HONEY_DARK, 2.2, opacity=0.55),
        line("M221 349 C244 351 274 350 294 346", HONEY_DARK, 2.2, opacity=0.55),
        p(
            "M123 294 C120 287 124 281 131 280 L139 282 C132 285 127 290 126 298 Z",
            HONEY_LIGHT,
            NAVY,
            4,
        ),
        p(
            "M297 294 C300 287 296 281 289 280 L281 282 C288 285 293 290 294 298 Z",
            HONEY_LIGHT,
            NAVY,
            4,
        ),
        five_star(178, 329, 9.5, HONEY, 3.1, -90),
        "</g>",
    ]


def page_face(state):
    out = []
    if state == "idle":
        for cx in (176, 244):
            out.append(
                p(
                    f"M {cx-16} 169 Q {cx} 161 {cx+16} 169 "
                    f"Q {cx+14} 184 {cx} 185 Q {cx-14} 184 {cx-16} 169 Z",
                    NAVY,
                    None,
                    0,
                )
            )
            out.append(circle(cx - 5, 173, 3.5, WHITE, 0.95))
            out.append(circle(cx + 4, 179, 1.5, BLUE_LIGHT, 0.55))
        out.append(line("M203 210 Q210 215 217 210", NAVY, 4.4))
    elif state == "hover":
        for cx in (176, 244):
            out.append(ellipse(cx, 172, 13.5, 16, NAVY))
            out.append(circle(cx - 4.5, 166, 5.2, WHITE, 0.95))
            out.append(circle(cx + 5, 178, 2.2, HONEY_LIGHT, 0.8))
        out.append(
            '<g transform="translate(210 215)">'
            + p(
                "M -5.8 -7 C 2 -7 6.5 -2 5 4 C 3.3 9 -2 9.5 -5 5 C -7.6 1 -7.6 -4 -5.8 -7 Z",
                "#7a3449",
                NAVY,
                3.8,
            )
            + ellipse(0, 5.4, 2.8, 1.5, "#ef9b93", opacity=0.85)
            + "</g>"
        )
    else:
        for cx in (176, 244):
            out.append(line(f"M {cx-16} 177 Q {cx} 158 {cx+16} 177", NAVY, 6.8))
            out.append(circle(cx - 13, 172, 2.5, HONEY_LIGHT))
        out.append(
            p(
                "M194 207 Q210 228 226 207 Q210 214 194 207 Z",
                "#743146",
                NAVY,
                4.3,
            )
        )
        out.append(ellipse(210, 219, 7, 3, "#ef9292", opacity=0.9))
    for cx in (148, 272):
        out.append(ellipse(cx, 196, 14, 8, HONEY, opacity=0.78))
        out.append(circle(cx - 6, 198, 1.4, HONEY_DARK, 0.55))
        out.append(circle(cx + 2, 200, 1.1, HONEY_DARK, 0.45))
    return out


def page_head(state):
    tilt = {"idle": 0, "hover": -3.4, "happy": 2.2}[state]
    out = [f'<g transform="rotate({tilt} 210 268)">']
    out.append(p(PAGE_STAR, CREAM, NAVY, 8))
    out.append('<g clip-path="url(#pageStarClip)">')
    out.append(
        p(
            "M292 92 C330 137 335 212 298 266 C320 243 327 198 316 157 Z",
            CREAM_SHADE,
            None,
            0,
            opacity=0.8,
        )
    )
    out.append(
        p(
            "M143 244 C178 279 249 287 295 251 C263 290 185 296 143 244 Z",
            CREAM_SHADE,
            None,
            0,
            opacity=0.6,
        )
    )
    out.append(
        p(
            "M122 208 C126 148 157 101 203 82 C166 115 147 155 145 213 Z",
            WHITE,
            None,
            0,
            opacity=0.5,
        )
    )
    out.append(ellipse(169, 97, 17, 7, WHITE, 0.55, extra='transform="rotate(-27 169 97)"'))
    out.append("</g>")
    out.append(p(PAGE_STAR, "none", NAVY, 8))
    out.append(five_star(157, 108, 12.5, HONEY_LIGHT, 3.4, -17))
    out.append(circle(153, 104, 2.1, WHITE, 0.65))
    out.extend(page_face(state))
    out.append("</g>")
    return out


def page_character(state):
    out = ['<g id="page-character">']
    out.extend(page_book())
    out.extend(page_head(state))
    out.extend(shelf())
    out.extend(perched_paw(128, CREAM, HONEY_DARK, WHITE, HONEY_DARK))
    out.extend(perched_paw(241, CREAM, HONEY_DARK, WHITE, HONEY_DARK))
    ribbon_tilt = {"idle": 0, "hover": -1.8, "happy": 2.4}[state]
    out.append(f'<g transform="rotate({ribbon_tilt} 232 338)">')
    out.append(p(PAGE_RIBBON, BLUE, NAVY, 6.4))
    out.append(
        p(
            "M229 341 L235 341 L238 376 L234 373 L232 374 Z",
            BLUE_LIGHT,
            None,
            0,
            opacity=0.9,
        )
    )
    out.append(
        p(
            "M235 342 L239 344 L242 377 L236 374 Z",
            BLUE_DARK,
            None,
            0,
            opacity=0.55,
        )
    )
    out.append("</g>")
    if state == "happy":
        out.append(sparkle(329, 92, 14, HONEY_LIGHT, 2.8, 12))
        out.append(sparkle(306, 69, 8.5, BLUE_LIGHT, 2.5, -8))
    out.append("</g>")
    return out


INK_BODY = (
    "M210 72 C220 86 231 98 243 106 C252 93 262 72 270 56 "
    "C276 45 288 50 289 64 C291 83 284 112 279 132 "
    "C301 159 315 195 315 237 C315 305 268 355 210 355 "
    "C152 355 105 305 105 237 C105 195 119 159 141 132 "
    "C136 112 129 83 131 64 C132 50 144 45 150 56 "
    "C158 72 168 93 177 106 C189 98 200 86 210 72 Z"
)


def inkdrop_face(state):
    out = []
    if state == "idle":
        for cx in (176, 244):
            out.append(
                p(
                    f"M {cx-17} 199 Q {cx} 191 {cx+17} 198 "
                    f"Q {cx+15} 213 {cx} 214 Q {cx-15} 213 {cx-17} 199 Z",
                    NAVY,
                    None,
                    0,
                )
            )
            out.append(circle(cx - 5, 202, 3.8, WHITE, 0.95))
            out.append(circle(cx + 4, 208, 1.6, VIOLET_LIGHT, 0.8))
        out.append(line("M202 235 Q206 240 210 235 Q214 240 218 235", NAVY, 4.2))
    elif state == "hover":
        for cx in (176, 244):
            out.append(ellipse(cx, 201, 14.5, 17, NAVY))
            out.append(circle(cx - 5, 194, 5.6, WHITE, 0.95))
            out.append(circle(cx + 5.5, 208, 2.4, VIOLET_LIGHT, 0.9))
            out.append(line(f"M {cx-13} 187 Q {cx} 179 {cx+13} 187", NAVY, 2.6))
        out.append(
            '<g transform="translate(210 239)">'
            + p(
                "M -5.8 -7 C 2 -7 6.5 -2 5 4 C 3.3 9 -2 9.5 -5 5 C -7.6 1 -7.6 -4 -5.8 -7 Z",
                "#692f50",
                NAVY,
                3.8,
            )
            + ellipse(0, 5.4, 2.8, 1.5, CORAL_LIGHT, opacity=0.9)
            + "</g>"
        )
    else:
        for cx in (176, 244):
            out.append(line(f"M {cx-17} 207 Q {cx} 187 {cx+17} 207", NAVY, 7))
            out.append(circle(cx - 14, 202, 2.6, CORAL_LIGHT))
        out.append(
            p(
                "M194 235 Q210 257 226 235 Q210 243 194 235 Z",
                "#652f4b",
                NAVY,
                4.4,
            )
        )
        out.append(ellipse(210, 248, 7.4, 3.2, CORAL_LIGHT, opacity=0.92))
        out.append(p("M198 235 L203 241 L207 235 Z", WHITE, None, 0, opacity=0.95))
    for cx in (148, 272):
        out.append(ellipse(cx, 228, 14.5, 8, ROSE, opacity=0.68))
        out.append(circle(cx - 6, 230, 1.4, CORAL_DARK, 0.4))
        out.append(circle(cx + 2, 232, 1.1, CORAL_DARK, 0.34))
    return out


def inkdrop_body_face(state):
    out = [p(INK_BODY, VIOLET, NAVY, 8)]
    out.append('<g clip-path="url(#inkBodyClip)">')
    out.append(
        p(
            "M247 121 C307 163 322 234 281 314 C309 287 318 251 315 231 "
            "C313 190 295 151 271 128 Z",
            VIOLET_DARK,
            None,
            0,
            opacity=0.52,
        )
    )
    out.append(
        p(
            "M107 252 C145 329 278 344 316 244 L316 305 C288 345 250 359 210 359 "
            "L101 359 Z",
            VIOLET_DARK,
            None,
            0,
            opacity=0.36,
        )
    )
    out.append(
        p(
            "M144 161 C151 119 176 93 211 77 C184 108 165 143 163 184 Z",
            WHITE,
            None,
            0,
            opacity=0.18,
        )
    )
    out.append(
        ellipse(
            162,
            149,
            15,
            31,
            VIOLET_LIGHT,
            opacity=0.38,
            extra='transform="rotate(24 162 149)"',
        )
    )
    out.append(circle(191, 111, 6, WHITE, 0.24))
    out.append("</g>")
    out.append(
        p(
            "M141 122 C139 104 142 82 149 68 C158 83 166 99 172 113 "
            "C162 116 151 119 141 122 Z",
            VIOLET_LIGHT,
            None,
            0,
            opacity=0.55,
        )
    )
    out.append(
        p(
            "M279 122 C281 104 278 82 271 68 C262 83 254 99 248 113 "
            "C258 116 269 119 279 122 Z",
            VIOLET_LIGHT,
            None,
            0,
            opacity=0.55,
        )
    )
    out.extend(inkdrop_face(state))
    return out


def ink_scarf(state):
    tail_angle_l = {"idle": 0, "hover": -3.5, "happy": 2.5}[state]
    tail_angle_r = {"idle": 0, "hover": 2.8, "happy": -2.0}[state]
    out = ['<g id="ink-scarf">']
    out.append(f'<g transform="rotate({tail_angle_r} 287 278)">')
    out.append(
        p(
            "M286 275 C298 289 303 305 300 319 L290 313 L286 324 "
            "C277 312 271 294 268 282 Z",
            CORAL_DARK,
            NAVY,
            6,
        )
    )
    out.append("</g>")
    out.append(f'<g transform="rotate({tail_angle_l} 132 279)">')
    out.append(
        p(
            "M133 275 C117 287 105 309 108 333 L120 326 L126 338 "
            "C141 327 149 305 153 286 Z",
            CORAL,
            NAVY,
            6.2,
        )
    )
    out.append(
        p(
            "M132 284 C121 298 115 313 115 329 L120 326 L124 332 "
            "C133 317 139 299 142 286 Z",
            CORAL_DARK,
            None,
            0,
            opacity=0.45,
        )
    )
    out.append("</g>")
    out.append(
        p(
            "M121 250 C146 264 177 271 210 271 C243 271 274 264 299 250 "
            "L306 281 C280 296 246 303 210 303 C174 303 140 296 114 281 Z",
            CORAL,
            NAVY,
            7,
        )
    )
    out.append(
        p(
            "M121 250 C146 264 177 271 210 271 C243 271 274 264 299 250 "
            "L302 260 C276 273 244 279 210 279 C176 279 144 273 118 260 Z",
            CORAL_LIGHT,
            None,
            0,
            opacity=0.52,
        )
    )
    out.append(
        p(
            "M125 277 C158 290 181 294 210 294 C243 294 270 288 298 277 "
            "L300 283 C274 295 244 301 210 301 C176 301 146 295 120 283 Z",
            CORAL_DARK,
            None,
            0,
            opacity=0.45,
        )
    )
    out.append(line("M139 264 C156 271 181 275 205 276", CORAL_DARK, 2.6, opacity=0.55))
    out.append(line("M248 278 C266 276 282 270 293 263", CORAL_DARK, 2.6, opacity=0.42))
    out.append(
        p(
            "M116 273 C113 261 124 253 135 259 C145 264 146 279 136 286 "
            "C126 292 118 285 116 273 Z",
            CORAL,
            NAVY,
            7,
        )
    )
    out.append(
        line(
            "M123 267 C125 261 131 259 136 263 C140 267 139 275 134 279",
            CORAL_LIGHT,
            2.8,
            opacity=0.65,
        )
    )
    out.append(line("M239 300 L239 306", NAVY, 3))
    out.append(
        p(
            "M240 301 C249 308 257 321 252 333 L240 344 L228 333 "
            "C223 321 231 308 240 301 Z",
            "#ffe7b7",
            NAVY,
            4.6,
        )
    )
    out.append(
        p(
            "M240 305 C247 312 252 322 249 331 L240 340 Z",
            "#e4b05e",
            None,
            0,
            opacity=0.65,
        )
    )
    out.append(line("M240 313 L240 334", NAVY, 2.8))
    out.append(circle(240, 320, 2.8, NAVY))
    out.append(circle(236, 309, 2, WHITE, 0.75))
    out.append("</g>")
    return out


def inkdrop_character(state):
    tilt = {"idle": 0, "hover": 2.6, "happy": -1.6}[state]
    out = ['<g id="inkdrop-character">', f'<g transform="rotate({tilt} 210 353)">']
    out.extend(inkdrop_body_face(state))
    out.extend(ink_scarf(state))
    out.append("</g>")
    out.extend(shelf())
    out.extend(perched_paw(128, VIOLET, VIOLET_DARK, VIOLET_LIGHT, VIOLET_DARK))
    out.extend(perched_paw(241, VIOLET, VIOLET_DARK, VIOLET_LIGHT, VIOLET_DARK))
    if state == "happy":
        out.append(sparkle(108, 131, 13, CORAL_LIGHT, 2.8, -10))
        out.append(sparkle(329, 101, 8.5, VIOLET_LIGHT, 2.5, 14))
    out.append("</g>")
    return out


def page_defs():
    return f'<clipPath id="pageStarClip"><path d="{PAGE_STAR}"/></clipPath>'


def inkdrop_defs():
    return f'<clipPath id="inkBodyClip"><path d="{INK_BODY}"/></clipPath>'


def build(kind, state):
    if kind == "page":
        defs = page_defs()
        content = page_character(state)
    else:
        defs = inkdrop_defs()
        content = inkdrop_character(state)
    return svg_document(defs, content)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [
        ("page", "idle"),
        ("page", "hover"),
        ("page", "happy"),
        ("inkdrop", "idle"),
        ("inkdrop", "hover"),
        ("inkdrop", "happy"),
    ]
    written = []
    for kind, state in jobs:
        name = f"{kind}-{state}.svg"
        target = OUT / name
        svg = build(kind, state)
        assert "<text" not in svg
        assert "href=" not in svg
        target.write_text(svg, encoding="utf-8")
        ET.fromstring(svg)
        written.append(name)
    print("\n".join(written))


if __name__ == "__main__":
    main()
