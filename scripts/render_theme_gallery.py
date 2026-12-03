#!/usr/bin/env python3
"""Capture a four-panel README comparison using the real Qt cards."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse

import render_readme as qt


PANELS = {
    "sakura_academy": ((224, 230, 250), (250, 226, 237), "#403853", qt.PAGE),
    "astral_night": ((89, 87, 126), (52, 51, 78), "#FFF0D5", qt.INKDROP),
    "manga_pop": ((255, 217, 132), (245, 191, 172), "#422B33", qt.PAGE),
    "cyber_hud": ((66, 91, 100), (38, 53, 66), "#BAFAF4", qt.INKDROP),
}


def build(destination):
    from PIL import Image
    from src.data_loader import read_library
    from src.paths import bundled_data_path

    app = qt.QApplication([])
    qt._configure_fonts(app)
    app.setQuitOnLastWindowClosed(False)
    qt.SCALE = 2.0
    qt.CardWidget._screen = lambda _: qt._CaptureScreen(4000, 4000)
    qt.CardWidget._top_right = lambda _: qt.QPoint(0, 0)
    library = read_library(bundled_data_path(), builtin=True)
    sentence = next((p for p in library if p.template.startswith("For anyone ready to")),None)
    if sentence is None:
        sentence = min(library, key=lambda p:len(p.template)+2*len(p.template_zh)+len(p.tip))
    dimension, gap = 800, 6
    paper = Image.new("RGB", (2*dimension+gap,2*dimension+gap),"#F8F8FC")
    ramp = Image.new("L", (2,2))
    ramp.putdata([0,123,132,255])
    ramp = ramp.resize((dimension,dimension),Image.Resampling.BILINEAR)

    for i,(key,(start,end,ink,mascot)) in enumerate(PANELS.items()):
        panel = qt.ImageOps.colorize(ramp,start,end).convert("RGBA")
        title = qt._caption(qt.THEMES[key].name, 33, ink, bold=True)
        panel.alpha_composite(title,(57,32))
        widget = qt._make_card(sentence,key,mascot,expanded=True,font_size="medium",pose="idle")
        snap = qt._snapshot(widget)[0]
        width = 716
        size = (width,round(width*snap.height/snap.width))
        if size[1] > 690:
            size=(round(690*snap.width/snap.height),690)
        snap=snap.resize(size,Image.Resampling.LANCZOS)
        x=(dimension-size[0])//2
        y=79+(dimension-79-size[1])//2
        qt._drop_shadow(panel,snap,x,y,9,.14)
        panel.alpha_composite(snap,(x,y))
        row,col=divmod(i,2)
        paper.paste(panel.convert("RGB"),(col*(dimension+gap),row*(dimension+gap)))
        widget.close()
        app.processEvents()
    destination.parent.mkdir(parents=True,exist_ok=True)
    paper.save(destination,optimize=True,compress_level=9)


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--output",type=Path,default=qt.ASSETS/"theme-gallery.png")
    args=cli.parse_args()
    with TemporaryDirectory(prefix="cet-themes-") as profile:
        qt._configure_environment(2.0,profile)
        qt._load_dependencies()
        build(args.output.resolve())
