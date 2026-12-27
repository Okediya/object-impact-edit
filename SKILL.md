---
name: object-impact-edit
description: Turn an ordinary object, product, or interface into a short cinematic action edit with a POV discovery, expanding cyan portal, detail shots, a beat-drop reveal, light sweeps, match cuts, and a glitch signature. Use for everyday-object edits, “edit anything” challenges, product hype reels, or a request for a shot plan, sound cue sheet, or rendered video in this style.
---

# Object Impact Edit

Make the viewer notice an ordinary thing twice. First let them find it in a real place. On the strongest hit, let them see why its shape, surface or movement deserves the whole frame.

## Choose the output

- Identify the subject, audience, destination, duration, available footage, sound, and authorized end credit. Use supplied details first. Default to a 1080×1440, 60 fps, 1,172-frame edit. Switch to 1080×1920 for a full-screen 9:16 request. Respect source cadence when 60 fps adds no detail.
- For a concept or shot list, deliver specific framing, actions, timestamps, sound cues and an asset checklist. Use the planner for exact frame counts. It needs only Python 3.10+.
- For a finished video, inspect the available takes and use them, or produce new shots with available tools when requested. If media is missing, finish the plan, identify the exact shots still needed and ask for the minimum missing material. Label a plan or proxy honestly.
- Use the user's branding, original text and approved or original sound. Keep the reference creator's identity, social icons, signature, media and recording out of new edits.

## Direct the sequence

Read [the cut and sound guide](references/direction.md) for timing, composition and substitutions. Define one recurring visual feature and a clear change in scale. Choose the first full hero frame **before** trimming the build.

1. Start in a mundane setting. Reveal the object small. If useful, place a two-line editorial hook in a white strip at the top.
2. Motivate the portal with an actual tilt, reflection or opening. Carry the same movement into a bright intermediate shot. Give the viewer a new spatial cue before the macros.
3. Alternate context and texture. Withhold the clean, centered view. Leave a short gap in the audio before the drop.
4. On the downbeat, land on the whole object. Keep its outline sharp and stable for several frames. Alternate scale and camera angle around one anchor. Use the upward glow on a silhouette only with a clean matte.
5. End the escalation on a readable wide shot. Cut to black with a brief, legible signature or user-specified call to action. Leave the last frames quiet.

## Build and review

Resolve script paths from this skill's directory. Use an absolute path to a fresh project directory, outside the skill. Read [the renderer guide](references/rendering.md) for media keys, source offsets, effects and verification.

```sh
python3 scripts/plan.py /work/edit --title "DAY 04|A COFFEE GRINDER" --credit "MILL"
python3 scripts/render.py /work/edit/edit.json /work/review.mp4 --preview 360
python3 scripts/render.py /work/edit/edit.json /work/final.mp4
```

Between planning and rendering, populate the manifest with real takes. To sync to music, mark the strongest transient and supporting hits by listening or using a waveform. Pass their seconds to `--drop` and `--hits`. The planner proposes a rhythm. It does not analyze audio. If scripts cannot run, reproduce the timings and layers in the available editor.

Inspect the preview at speed, then step through the portal edge, hero landing, matte and credit. Fix jump cuts, rim spill, clipped text, unintended duplicate angles and timing drift. Confirm the final file decodes, has the expected frame count, and includes sound only when intended. Deliver the requested output with any meaningful substitutions clearly identified.
