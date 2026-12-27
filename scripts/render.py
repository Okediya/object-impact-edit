#!/usr/bin/env python3
"""Render an Object Impact Edit manifest with FFmpeg, NumPy and Pillow."""
import argparse
import json
import math
import shutil
import subprocess
import tempfile
from contextlib import contextmanager, ExitStack
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

EFFECTS = {"open","drift","push","punch","pull","smear","portal","charge","credit"}

def clamp(t):
    return max(0., min(1., t))

def smooth(t):
    t = clamp(t)
    return t*t*(3-2*t)

def local(root, name):
    path = (root/name).resolve()
    if not path.is_file():
        raise ValueError(f"Missing media: {path}")
    return path

def check(edit, root):
    w, h, fps = edit["width"], edit["height"], edit["fps"]
    if not all(type(k) is int for k in (w,h,fps,edit["frames"])) or not (
        144 <= min(w,h) <= max(w,h) <= 4096 and w%2 == h%2 == 0 and
        15 <= fps <= 120 and 1 <= edit["frames"] <= 90*fps):
        raise ValueError("Check output dimensions, frame rate and duration.")
    cursor = 0
    for shot in edit["shots"]:
        name, fx = shot["id"], shot["effect"]
        if (type(shot["start"]) is not int or shot["start"] != cursor or
            type(shot["end"]) is not int or shot["end"] <= cursor):
            raise ValueError(f"{name}: check shot boundaries.")
        if fx not in EFFECTS or (fx == "portal" and not cursor):
            raise ValueError(f"{name}: invalid effect or placement.")
        cursor = shot["end"]
        if fx == "credit":
            continue
        src = edit["media"][shot["media"]]
        local(root, src["path"])
        if not 0 < shot["speed"] <= 16 or not 0 <= shot["offset"] < 86400:
            raise ValueError(f"{name}: invalid offset or speed.")
        x,y = src["anchor"]
        if not (0 <= x <= 1 and 0 <= y <= 1):
            raise ValueError(f"{name}: use a normalized anchor.")
        if fx == "charge" and src.get("mask"):
            local(root, src["mask"])
    if cursor != edit["frames"]:
        raise ValueError("Shot list and frame count disagree.")
    if edit.get("audio"):
        local(root, edit["audio"])
    if edit.get("font"):
        local(root, edit["font"])

@contextmanager
def decode(path, shot, w, h, fps, mask=False):
    n = shot["end"]-shot["start"]
    fmt = "gray" if mask else "rgb24"
    vf = (f"setpts=(PTS-STARTPTS)/{shot['speed']},fps={fps},"
          f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,"
          f"crop={w}:{h},setsar=1")
    cmd = ["ffmpeg","-v","error","-nostdin","-threads","2","-ss",str(shot["offset"]),
           "-i",str(path),"-an","-filter_threads","2","-vf",vf,"-frames:v",str(n),
           "-f","rawvideo","-pix_fmt",fmt,"pipe:1"]
    def read():
        size = w*h*(1 if mask else 3)
        data = proc.stdout.read(size)
        if len(data) != size:
            until = shot["offset"] + n*shot["speed"]/fps
            raise ValueError(f"{shot['id']}: {path.name} could not supply frames through {until:.3f}s. Check length and decoding.")
        return Image.frombytes("L" if mask else "RGB", (w,h), data)
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        try:
            yield read
        finally:
            proc.stdout.close()
            if proc.poll() is None:
                proc.terminate()
            proc.wait()

def zoom(im, factor, anchor):
    w,h = im.size
    dx,dy = (1-1/factor)*w, (1-1/factor)*h
    x,y = dx*anchor[0], dy*anchor[1]
    return im.resize((w,h), Image.Resampling.BICUBIC, (x,y,x+w-dx,y+h-dy))

def overlay(im, color, amount):
    return Image.blend(im, Image.new("RGB", im.size, color), clamp(amount))

def field(a):
    return Image.fromarray(np.uint8(255*np.clip(a, 0, 1)))

def portal(previous, current, r, t):
    if t >= .98:
        return current
    radius = .025 + 1.64*t**2.4
    dist = np.abs(r-radius)
    mask = field((radius-r)*125+.5)
    out = Image.composite(current, previous, mask)
    halo = field(.52*np.maximum(1-dist/.11,0)**2)
    out.paste((22,190,255), mask=halo)
    out.paste((207,254,255), mask=field((.024-dist)*85))
    return overlay(out, (225,249,255), .52*max(0,1-abs(t-.59)*7))

def charge(im, mask, t):
    w,h = im.size
    yy = np.arange(h,dtype=np.float32)[:,None]/h
    d = yy-(1.09-1.22*smooth(t))
    strength = 1-smooth((t-.77)/.23)
    if mask is None:
        light = field(np.broadcast_to(np.maximum(0,1-np.abs(d)/.105)*strength*.36,(h,w)))
        im.paste((255,207,133),mask=light)
        return im
    alpha = np.asarray(mask,dtype=np.float32)*(strength/255)
    fill = field(np.clip(d*70,0,1)*alpha)
    line = field(np.maximum(0,1-np.abs(d)/.03)*alpha*1.8)
    tint = ImageOps.colorize(ImageOps.grayscale(im), "#b93303","#fff87e",mid="#ff9b0d")
    im.paste(tint, mask=fill)
    im.paste((255,137,17),mask=line.filter(ImageFilter.GaussianBlur(.018*w)))
    im.paste((255,255,218),mask=line)
    return im

def caption(text, wh, font_path, credit=False):
    w,h = wh
    lines = text.strip().replace("|","\n")
    size = max(10,round(h*.045))
    draw = ImageDraw.Draw(Image.new("L",(1,1)))
    def measure(size):
        try:
            font = ImageFont.truetype(font_path or "DejaVuSans-Bold.ttf", size)
        except OSError:
            if font_path:
                raise
            font = ImageFont.load_default(size=size)
        args = dict(font=font, spacing=round(.06*size),align="center")
        x,y,r,b = draw.multiline_textbbox((0,0),lines,**args)
        return args,x,y,r-x,b-y
    _,_,_,tw,th = measure(size)
    scale = min((.68 if credit else .93)*w/max(1,tw), (.08 if credit else .102)*h/max(1,th))
    args,x,y,tw,th = measure(max(6,int(size*min(1.6,scale))))
    canvas = Image.new("RGB",(w,h if credit else round(.13*h)), "black" if credit else "white")
    if tw > w*.97 or th > canvas.height*.95:
        raise ValueError("Shorten the headline or credit.")
    ImageDraw.Draw(canvas).multiline_text(((w-tw)/2-x,(canvas.height-th)/2-y),lines,
                                          fill="#ffb4bd" if credit else "black", **args)
    return canvas

def sign(card, t, elapsed):
    im = card.copy()
    w,h = im.size
    if elapsed < .18 or .62 < t < .665:
        for i in range(7):
            y = round(h*(.447+i*.015))
            band = card.crop((0,y,w,y+max(1,round(h*.015))))
            im.paste(band,(round(w*.038*math.sin(107*elapsed+i*4)),y))
    return overlay(im, "black", smooth((t-.88)/.12))

def compose(edit,root,w,h):
    fps = edit["fps"]
    font = str(local(root,edit["font"])) if edit.get("font") else None
    title = caption(edit["title"],(w,h),font) if edit.get("title") else None
    card = caption(edit["credit"],(w,h),font,True) if edit.get("credit") else Image.new("RGB",(w,h))
    prev = None
    for shot in edit["shots"]:
        n,fx = shot["end"]-shot["start"],shot["effect"]
        if fx == "credit":
            for i in range(n):
                yield sign(card,i/max(1,n-1),i/fps)
            prev = None
            continue
        src = edit["media"][shot["media"]]
        anchor = src["anchor"]
        radius = None
        if fx in ("portal","open"):
            yy,xx = np.ogrid[:h,:w]
            radius = np.sqrt(((xx/w-.5)*2)**2+((yy/h-.5)*1.87)**2).astype(np.float32)
        if fx=="portal" and prev is None:
            raise ValueError("Portal needs a previous video shot.")
        if fx == "charge" and not src.get("mask"):
            print(f"{shot['id']}: no mask supplied, using a soft light pass.")
        with ExitStack() as stack:
            read = stack.enter_context(decode(local(root,src["path"]),shot,w,h,fps))
            matte = None
            if fx == "charge" and src.get("mask"):
                matte = stack.enter_context(decode(local(root,src["mask"]),shot,w,h,fps,True))
            for i in range(n):
                im = read()
                t,sec = i/max(1,n-1), i/fps
                if fx == "open" and t < .27:
                    im = Image.composite(im,Image.new("RGB",(w,h)),field((t*7-radius)*1.9))
                elif fx == "portal":
                    im = portal(prev,im,radius,t)
                elif fx == "push":
                    im = zoom(im,1+.145*smooth(t),anchor)
                elif fx == "pull":
                    im = zoom(im,1+.18*(1-t)**3,anchor)
                elif fx == "punch":
                    kick = (1-clamp(sec/.16))**3
                    im = zoom(im,1+.125*kick+.035*t,anchor)
                    if kick > .1:
                        im = overlay(im,(255,246,218),.145*kick)
                elif fx == "smear":
                    amt = math.sin(math.pi*t)
                    im = zoom(im,1+.25*smooth(t),anchor)
                    small = im.resize((max(8,round(w/(1+amt*w*.045))),h),Image.Resampling.BILINEAR)
                    im = overlay(small.resize((w,h),Image.Resampling.BILINEAR),"white",.58*amt**4)
                elif fx == "charge":
                    im = charge(im, matte() if matte else None,t)
                if i == n-1:
                    prev = im.copy()
                if title is not None and fx == "open":
                    im.paste(title,(0,0))
                yield im

def render(edit, root, output, preview):
    check(edit,root)
    w,h,fps = edit["width"],edit["height"],edit["fps"]
    if preview and w > preview:
        h,w = round(h*preview/w/2)*2,preview
    if output.suffix.lower() != ".mp4" or output.exists():
        raise ValueError("Use a new .mp4 output path.")
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        dest = Path(tmp)/"edit.mp4"
        cmd = ["ffmpeg","-v","error","-nostdin","-f","rawvideo","-pix_fmt","rgb24",
               "-s",f"{w}x{h}","-r",str(fps),"-i","pipe:0"]
        if edit.get("audio"):
            dur = edit["frames"]/fps
            cmd += ["-i",str(local(root,edit["audio"])),"-map","0:v","-map","1:a:0",
                    "-af",f"apad,atrim=duration={dur:.8f},afade=t=out:st={dur-.08:.8f}:d=0.08",
                    "-c:a","aac","-b:a","192k","-ar","48000"]
        else:
            cmd += ["-an"]
        cmd += ["-c:v","libx264","-pix_fmt","yuv420p","-crf","23" if preview else "17",
                "-preset","veryfast" if preview else "medium","-threads","4","-movflags","+faststart",str(dest)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for frame in compose(edit,root,w,h):
                proc.stdin.write(frame.tobytes())
            proc.stdin.close()
            if proc.wait():
                raise ValueError("FFmpeg encoding failed.")
        dest.rename(output)
    print(f"{output}  {w}x{h}  {fps} fps  {edit['frames']} frames")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--preview",type=int,help="Limit width to this even number of pixels")
    a = p.parse_args()
    if not shutil.which("ffmpeg"):
        p.error("Install FFmpeg with libx264 on PATH.")
    if a.preview is not None and (a.preview<144 or a.preview%2):
        p.error("Choose an even preview width of at least 144.")
    try:
        edit = json.loads(a.manifest.read_text(encoding="utf8"))
        render(edit,a.manifest.resolve().parent,a.output,a.preview)
    except (ValueError, OSError, KeyError, TypeError, OverflowError) as e:
        p.error(str(e))

if __name__ == "__main__":
    main()
