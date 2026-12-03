#!/usr/bin/env python3
"""Render only the README demo, from actual CET-Corner Qt controls."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse

import render_readme as qt


def render(output):
    from PIL import Image, ImageDraw
    from src.data_loader import read_library
    from src.paths import bundled_data_path

    app = qt.QApplication([])
    qt._configure_fonts(app)
    app.setQuitOnLastWindowClosed(False)
    qt.CardWidget._screen = lambda _: qt._CaptureScreen(4000, 4000)
    qt.CardWidget._top_right = lambda _: qt.QPoint(0, 0)
    qt.SCALE = 2.0
    library = read_library(bundled_data_path(), builtin=True)
    examples = sorted((item for item in library if len(item.examples) >= 2), key=lambda item:max(len(e.en)+2*len(e.zh) for e in item.examples)+len(item.tip))
    a = qt._make_card(examples[0], "sakura_academy", qt.PAGE,
                      expanded=False, font_size="medium")
    b = qt._make_card(examples[2], "manga_pop", qt.INKDROP,
                      expanded=True, font_size="medium", view="example")

    width, height = 700, 830
    left, top, card_width = 50, 40, 600
    # A quiet, cool surround keeps high-contrast card text and the sprite in focus.
    backdrop = Image.new("RGB", (width, height))
    for y in range(height):
        t = y / (height - 1)
        color = tuple(round(v+(w-v)*t) for v,w in zip((45,59,82),(29,39,59)))
        ImageDraw.Draw(backdrop).line((0,y,width,y), fill=color)

    frames, durations = [], []
    def render_card(card, arrow=None, click=False):
        snap, logical_w, logical_h = qt._snapshot(card)
        scale = card_width / logical_w
        draw_height = round(logical_h * scale)
        if top+draw_height>height-15:
            raise RuntimeError(f"card clipped ({draw_height}px)")
        frame = backdrop.convert("RGBA")
        snap = snap.resize((card_width, draw_height), Image.Resampling.LANCZOS)
        frame.alpha_composite(snap, (left, top))
        if arrow:
            x,y=arrow
            d=ImageDraw.Draw(frame)
            if click:
                d.ellipse((x-14,y-14,x+14,y+14),fill="#F9E4ED",outline="#9B3B69",width=2)
            d.polygon([(x,y),(x+3,y+22),(x+8,y+16),(x+14,y+23),(x+18,y+20),
                       (x+12,y+13),(x+21,y+12)],fill="white",outline="#202636",width=2)
        return frame.convert("RGB")

    def add(frame, ms):
        key=frame.tobytes()
        if frames and key==add.last:
            durations[-1]+=ms
        else:
            frames.append(frame)
            durations.append(ms)
            add.last=key
    add.last=None

    def coords(card, target):
        p=target.mapTo(card,target.rect().center())
        s=card_width/card.width()
        return (round(left+p.x()*s),round(top+p.y()*s))

    def move(card, start, end, steps=8):
        for n in range(1,steps+1):
            t=n/steps
            t=t*t*(3-2*t)
            xy=tuple(round(v+(w-v)*t) for v,w in zip(start,end))
            add(render_card(card,xy),45)
        return end

    def operate(card, current, button, hold=1200):
        if not button.isVisible(): raise RuntimeError("target control is not visible")
        xy=move(card,current,coords(card,button))
        add(render_card(card,xy,True),110)
        button.click()
        qt._settle(card)
        qt._pose(card,"happy")
        app.processEvents()
        add(render_card(card,xy),hold)
        return xy

    add(render_card(a),850)
    arrow=move(a,(30,250),(570,168))
    a._expanded=True
    a._animation.stop()
    for i in range(1,17):
        t=i/16
        a._set_progress(1-(1-t)**3)
        app.processEvents()
        add(render_card(a,arrow),42)
    qt._settle(a)
    app.processEvents()
    add(render_card(a,arrow),1100)
    arrow=operate(a,arrow,a._mode_buttons["example"],1700)
    arrow=operate(a,arrow,a._example_buttons[1],2100)

    add(render_card(b),1100)
    b._details.recall_requested.emit(True)
    qt._settle(b)
    qt._pose(b,"hover")
    app.processEvents()
    add(render_card(b),1550)
    operate(b,(675,570),b._reveal_button,1700)

    output.parent.mkdir(parents=True,exist_ok=True)
    # Use a shared palette and retain unchanged pixels between frames.
    sheet=Image.new("RGB",(700,830))
    picks=sorted({round(i*(len(frames)-1)/11) for i in range(12)})
    for n,i in enumerate(picks):
        thumb=frames[i].resize((175,207), Image.Resampling.LANCZOS)
        sheet.paste(thumb,((n%4)*175,(n//4)*207))
    palette=sheet.quantize(colors=256)
    packed=[frame.quantize(palette=palette,dither=Image.Dither.NONE) for frame in frames]
    packed[0].save(output,save_all=True,append_images=packed[1:],duration=durations,
                   loop=0,optimize=True,disposal=1)
    with Image.open(output) as gif:
        print(f"{gif.width}x{gif.height}; {gif.n_frames} frames; {sum(durations)/1000:.1f}s")
    a.close()
    b.close()


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--output",type=Path,default=qt.ASSETS/"study-demo.gif")
    args=cli.parse_args()
    with TemporaryDirectory(prefix="cet-hero-") as profile:
        qt._configure_environment(2.0,profile)
        qt._load_dependencies()
        render(args.output.resolve())
