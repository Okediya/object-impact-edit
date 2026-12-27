# Planner and renderer

## Plan from real beats

Use Python 3.10 or newer. Run the commands from the folder containing SKILL.md. Substitute a new writable project directory for the examples. The planner uses the standard library.

```sh
python3 scripts/plan.py project --size 1080x1920 --seconds 12 --fps 30 --drop 4.8 --hits 5.48 6.04 7.85 --title "DAY 04|A COFFEE GRINDER" --credit "MILL"
```

Read `project/shots.csv` in an editor or spreadsheet. Modify `project/edit.json` to drive the renderer. The CSV is a snapshot of the initial plan. Later edits to either file do not update the other. The planner protects existing files.

- Durations range from 5 to 90 seconds with integer frame rates of 15–120 fps and even dimensions of 144–4096 pixels. Use practical combinations for the target device. Very short cuts need at least two frames each.
- `--drop` is the first full reveal in seconds, between 20% and 70% of the runtime. The planner independently scales the sections before and after that frame. Use `--hits` for later transient times in seconds. Post-drop edits can move up to 140 ms to a nearby marker if there is adequate space on both sides. The end credit and main hit stay fixed.
- Use zero-based frame numbers. A shot contains its start frame and excludes its end. The next start must equal the preceding end. Total frames are rounded once. Recheck the actual sound after rounding.
- A vertical bar in a title creates a line break. Leave title empty for a clean opening. Set a short credit or leave it empty for a black tail. A local TrueType font can be specified with the top-level `font` field, especially for non-Latin text.

## Bind the footage

Copy local clips into the project folder or set paths relative to the manifest. Use upright, square-pixel SDR footage and matched orientations for masks. The renderer scales to cover and center-crops. Prepare off-center framing in advance. Do not pass a URL. Keep the working folder separate from a shared skill.

| Key | Default file | Shot |
| --- | --- | --- |
| pov | pov.mp4 | Tilt or human discovery |
| sky | sky.mp4 | Portal destination and continuation |
| high | high.mp4 | High or overhead context |
| detail | detail.mp4 | Distinctive part |
| macro | macro.mp4 | Texture or edge |
| front | front.mp4 | Complete silhouette, stable front |
| side | side.mp4 | Three-quarter or side angle |
| back | back.mp4 | Reverse or wider alternative |

For each entry in `media`, set `path` and `anchor`. The latter is an [x, y] zoom pivot in the center-cropped frame, from 0 to 1. For example, the following is a single front entry.

```json
{
  "path": "takes/hero.mp4",
  "anchor": [0.5, 0.55],
  "mask": "takes/hero-matte.mp4"
}
```

The optional mask must be a synchronized grayscale video with a white subject on black, aligned with the source at the same source times. Only `charge` consumes a mask. Without one it runs a broad, gentle light sweep.

Select each shot's `media` key and set `offset` in source seconds, plus `speed` as a multiplier. For example, one second at 1.5 consumes 1.5 source seconds. Allow at least two extra source frames beyond each out point. Slowing footage duplicates frames when needed. Plan true slow motion with high-frame-rate inputs.

Calculate the required source end as `offset + (end - start) * speed / fps`. If reusing a file, set offsets deliberately. The default offsets continue the portal into the bridge, hero into charge, and last charge into resolve. When changing either half, update the continuation. Other inserts start at zero until assigned. Use additional media keys for alternate takes.

Set top-level `audio` to the relative path of a finished mix starting at timeline zero, or leave it null for silence. Camera audio is dropped. The renderer trims or silence-pads the mix and fades its last 80 ms. It does not generate music or effects. For the reference stop, end the musical phrase at the start of the credit in the mix.

## Render and verify

Install FFmpeg with libx264, including ffprobe, on PATH. Install the Python packages in the chosen environment. Use `python` in place of `python3` where appropriate.

```sh
python3 -m pip install "Pillow>=10.1" "numpy>=1.24"
python3 scripts/render.py project/edit.json review.mp4 --preview 360
python3 scripts/render.py project/edit.json final.mp4
ffprobe -v error -count_frames -show_entries stream=codec_name,width,height,r_frame_rate,nb_read_frames,duration -of json final.mp4
ffmpeg -v error -i final.mp4 -f null -
```

Pick fresh output names for each revision. The preview limits width while retaining the timeline and aspect ratio to within even-pixel rounding. The final uses H.264, 4:2:0, fast start and optional 48 kHz AAC.

Available effects are `open` (shadow reveal and optional title), `portal` (previous video's held frame to the new shot), `drift` (untouched clip motion), `push`, `pull`, `punch`, `smear`, `charge` and `credit`. For continuous movement on both sides of a portal, composite two moving layers in an editor. The built-in renderer uses the final outgoing frame behind the ring. For a quieter edit, replace smear and punch with drift.

If a clip ends early, re-trim the source offset, select a longer take or re-time the shot. The renderer refuses to freeze missing frames. For every delivery compare the decoded video frame count with `frames`, check that the first hero frame is on the intended hit, and watch the entire output once at normal speed.
