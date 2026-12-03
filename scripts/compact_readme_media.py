from pathlib import Path
import sys
from PIL import Image
source,target=map(Path,sys.argv[1:3])
target.mkdir(exist_ok=True,parents=True)
for name,maxw,colors in [('browser.png',1440,160),('themes.png',1360,192)]:
    with Image.open(source/name) as im:
        im=im.convert("RGB")
        im.thumbnail((maxw,1700),Image.Resampling.LANCZOS)
        im.quantize(colors=colors,dither=Image.Dither.NONE).save(target/name,optimize=True)
with Image.open(source/'demo.gif') as im:
    frames=[]; durations=[]
    for i in range(im.n_frames):
        im.seek(i)
        fr=im.convert("RGB")
        fr.thumbnail((760,760),Image.Resampling.LANCZOS)
        frames.append(fr)
        durations.append(im.info['duration'])
    sheet=Image.new("RGB",(240,160*(len(frames)+3)),"#edf0f7")
    for i,frame in enumerate(frames):
        fr=frame.copy()
        fr.thumbnail((240,160),Image.Resampling.LANCZOS)
        sheet.paste(fr,(0,160*i))
    sprites=sorted((source/"mascots").glob("*.png"))
    for n,f in enumerate(sprites):
        with Image.open(f) as p:
            p=p.convert("RGBA");p.thumbnail((116,152),Image.Resampling.LANCZOS);sheet.paste(p,((n%2)*120,160*(len(frames)+n//2)),p)
    pal=sheet.quantize(colors=144,dither=Image.Dither.NONE)
    qs=[f.quantize(palette=pal,dither=Image.Dither.NONE) for f in frames]
    qs[0].save(target/'demo.gif',save_all=True,append_images=qs[1:],duration=durations,optimize=True,loop=0,disposal=1)
for f in target.glob('*'): print(f.name,f.stat().st_size)
