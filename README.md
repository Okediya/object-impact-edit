# Object Impact Edit

Turn an ordinary object into the hero of a short action edit. Start with a casual glance, dive through a cyan portal, cut to tiny details, then reveal the entire object on the strongest beat.

This is a reusable **AI agent skill** with a frame-accurate shot planner and a local video renderer. The default sequence has 22 shots across 1,172 frames at 60 fps. You can change the duration, aspect ratio, frame rate, title, credit and beat markers.

## Use it with an agent

Clone the directory into your agent's skills folder, or ask an agent that can read a repository to follow [SKILL.md](SKILL.md) and its linked guides. Keep the `scripts` and `references` folders alongside it.

```sh
git clone https://github.com/Okediya/object-impact-edit.git
cd object-impact-edit
```

Try a planning prompt with no media attached.

> Use $object-impact-edit to plan a 12-second vertical edit of a coffee grinder. Use the rim of the coffee cup as the portal and land the full grinder at 4.8 seconds. Give me the shot list, sound cues and footage checklist.

Or supply footage and a mix for a render.

> Use $object-impact-edit on my clips. Open with the desk, travel through the camera lens and reveal the entire camera at 8.2 seconds. Sync the following cuts to the hits in my mix. Finish on the word LUMEN. Render a 3:4 MP4 and check the timing.

## How the edit works

| Time in the default cut | Picture | Sound cue |
| --- | --- | --- |
| 0–2.40 s | Find the object in a real setting | Filtered intro |
| 2.40–4.22 s | Expand a glowing ring into a new space | Air rush and decay |
| 4.22–8.20 s | Move from context to texture | Dry clicks, rise and pause |
| 8.20–11.45 s | Land the full silhouette and sweep light upward | Main downbeat |
| 11.45–17.53 s | Alternate angles, smears and sharp holds | Short accents and bass hits |
| 17.53–19.53 s | Resolve a glitch signature on black | Stop and short tail |

See the [shot and sound guide](references/direction.md) for frame ranges and ways to adapt the technique to another subject.

## Run it locally

The planner needs Python 3.10 or newer. On Windows, use `python` if `python3` is unavailable.

```sh
python3 scripts/plan.py project --title "DAY 04|A COFFEE GRINDER" --credit "MILL"
```

This writes an editable `project/edit.json` and a `project/shots.csv` shot list. To plan a different cut, choose a fresh directory.

```sh
python3 scripts/plan.py ../vertical-edit --seconds 12 --size 1080x1920 --fps 30 --drop 4.8 --hits 5.48 6.04 7.85
```

For rendering, install FFmpeg with libx264 and ffprobe on your PATH. Install the Python dependencies in your environment.

```sh
python3 -m pip install -r requirements.txt
```

1. Put your footage in the project directory. The default filenames are `pov.mp4`, `sky.mp4`, `high.mp4`, `detail.mp4`, `macro.mp4`, `front.mp4`, `side.mp4` and `back.mp4`. Multiple entries can point to one long take.
2. Edit the media paths, anchors and source offsets in `edit.json`. Set `audio` to your finished mix or leave it null for silence. Add a synchronized mask to the front shot for a subject-only glow.
3. Review the preview, adjust your framing and timing, then render the final cut.

```sh
python3 scripts/render.py project/edit.json review.mp4 --preview 360
python3 scripts/render.py project/edit.json final.mp4
```

The [rendering guide](references/rendering.md) covers media preparation, effect controls, beat markers and output checks. The renderer uses your footage and mix. It does not generate source shots, track an object, detect beats or supply a soundtrack. With no mask it uses a soft light sweep. No reference footage, creator marks or music are bundled.

## Verify your setup

```sh
python3 -m unittest discover -s tests -v
```

The tests check timing, beat alignment, input validation, project preservation and a short MP4 render using temporary test patterns and silent audio. The render test requires FFmpeg and ffprobe.
