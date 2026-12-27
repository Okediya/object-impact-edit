#!/usr/bin/env python3
"""Build a gap-free, frame-numbered object edit and an editable media manifest."""
import argparse
import csv
import json
import math
from pathlib import Path

FPS, DROP, END = 60, 492, 1172
# Editorial starting points. Cut on the supplied recording's transients when available.
CUES = [
    (0, "discover", "pov", "open", "Lift from foreground to a small distant subject.", "Room tone, low-pass intro"),
    (144, "portal", "sky", "portal", "Expand a cool oval through the previous shot into sky or negative space.", "Reverse rush, short snap"),
    (194, "bridge", "sky", "drift", "Carry the tilt through the new space.", "Let the air tail decay"),
    (253, "locate", "high", "push", "Look down at the subject in context.", "Dry click"),
    (316, "surface", "detail", "punch", "Find one recognizable texture or seam.", "Short tick"),
    (369, "edge", "macro", "push", "Fill the frame with the accent color and a hard edge.", "Rising pressure"),
    (424, "approach", "high", "pull", "Unwind toward the hero axis.", "Accelerate the rise"),
    (469, "breath", "macro", "smear", "Let the edge streak into the downbeat.", "Cut the bed briefly"),
    (492, "hero", "front", "punch", "Land on a complete, sharp silhouette. Hold the axis.", "Main drop"),
    (546, "charge", "front", "charge", "Sweep light up a tracked subject.", "Electrical rise"),
    (615, "kick", "side", "punch", "Match the center from a new side.", "Bass hit"),
    (657, "detail-hit", "detail", "punch", "Cut tight on the identifying feature.", "Tick"),
    (687, "reset", "high", "smear", "Release the motion into a brief exposure bloom.", "Swish"),
    (712, "reverse", "back", "pull", "Reveal the reverse angle.", "Bass hit"),
    (766, "lock", "side", "punch", "Match-cut the outline. Keep the base planted.", "Hard hit"),
    (826, "spark", "macro", "punch", "Snap to texture.", "Tick"),
    (855, "echo", "front", "push", "Reestablish the whole subject.", "Low hit"),
    (888, "whip", "side", "smear", "Whip across a contrasting plane.", "Swish"),
    (914, "wide", "back", "punch", "Return wide with clean separation.", "Bass hit"),
    (960, "last-charge", "front", "charge", "Bring the accent back brighter.", "Final rise"),
    (1006, "resolve", "front", "pull", "Let the last full silhouette settle.", "Last impact and decay"),
    (1052, "sign", None, "credit", "Cut to black and settle a short signature.", "Stop, short tail"),
]

def build(seconds=END/FPS, fps=FPS, drop=None, width=1080, height=1440, hits=()):
    if not 15 <= fps <= 120 or not 5 <= seconds <= 90:
        raise ValueError("Use 5–90 seconds and 15–120 fps.")
    if min(width, height) < 144 or max(width, height) > 4096 or width % 2 or height % 2:
        raise ValueError("Use even dimensions from 144 to 4096.")
    total = round(seconds*fps)
    beat = round((seconds*DROP/END if drop is None else drop)*fps)
    if not .2*total <= beat <= .7*total:
        raise ValueError("Place the drop between 20% and 70% of the runtime.")
    def warp(f):
        if f <= DROP:
            return round(f*beat/DROP)
        return beat + round((f-DROP)*(total-beat)/(END-DROP))
    starts = [warp(c[0]) for c in CUES]+[total]
    marks = sorted({round(t*fps) for t in hits})
    if any(m < 0 or m >= total for m in marks):
        raise ValueError("Hit markers must be inside the edit.")
    used = set()
    minimum = max(2, round(.12*fps))
    for i, (f, *_) in enumerate(CUES):
        if f <= DROP or f == CUES[-1][0]:
            continue
        options = [m for m in marks if m not in used and abs(m-starts[i]) <= .14*fps
                   and starts[i-1]+minimum <= m <= starts[i+1]-minimum]
        if options:
            starts[i] = min(options, key=lambda m: abs(m-starts[i]))
            used.add(starts[i])
    shots, media = [], {}
    for i, (_, name, key, effect, framing, sound) in enumerate(CUES):
        start, end = starts[i:i+2]
        if end-start < 2:
            raise ValueError("Cuts are too short. Lengthen the edit or raise fps.")
        shot = dict(id=name, start=start, end=end, media=key, offset=0.0,
                    speed=1.0, effect=effect, framing=framing, sound=sound)
        if key:
            media[key] = dict(path=key+".mp4", anchor=[.5,.5])
        if name == "bridge":
            shot["offset"] = (start-starts[1])/fps
        if name in ("charge","resolve"):
            shot["offset"] = (start-starts[i-1])/fps
        shots.append(shot)
    return dict(fps=fps, width=width, height=height, frames=total, drop=beat,
                title="", credit="", audio=None, media=media, shots=shots)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path, help="New directory for edit.json and shots.csv")
    p.add_argument("--seconds", type=float, default=END/FPS)
    p.add_argument("--fps", type=int, default=FPS)
    p.add_argument("--drop", type=float, help="First full hero hit, in seconds")
    p.add_argument("--size", default="1080x1440")
    p.add_argument("--hits", type=float, nargs="+", default=[], help="Other hits in seconds")
    p.add_argument("--title", default="")
    p.add_argument("--credit", default="")
    a = p.parse_args()
    try:
        w, h = map(int, a.size.lower().split("x"))
        if any(not math.isfinite(v) for v in [a.seconds, *a.hits, *([a.drop] if a.drop is not None else [])]):
            raise ValueError("Timing must be finite.")
        edit = build(a.seconds, a.fps, a.drop, w, h, a.hits)
        edit.update(title=a.title, credit=a.credit)
        a.output.mkdir(parents=True, exist_ok=True)
        if any((a.output/f).exists() for f in ("edit.json", "shots.csv")):
            p.error("Choose a fresh folder to preserve the existing edit.")
        (a.output/"edit.json").write_text(json.dumps(edit, indent=2)+"\n", encoding="utf8")
        with (a.output/"shots.csv").open("x", newline="", encoding="utf8") as f:
            out = csv.writer(f)
            out.writerow(["id","in_frame","out_exclusive","in_seconds","out_seconds","media","effect","framing","sound"])
            for s in edit["shots"]:
                out.writerow([s["id"], s["start"], s["end"], f'{s["start"]/a.fps:.4f}',
                              f'{s["end"]/a.fps:.4f}', s["media"], s["effect"], s["framing"], s["sound"]])
    except (OSError, ValueError, OverflowError) as e:
        p.error(str(e))
    print(f'{len(edit["shots"])} shots, {edit["frames"]} frames, drop at {edit["drop"]}. Edit {a.output/"edit.json"}')

if __name__ == "__main__":
    main()
