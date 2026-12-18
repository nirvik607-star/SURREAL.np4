# Intro renderer

Run from repo root with Python 3.10+, FFmpeg and FFprobe (tested with FFmpeg 7.1, libx264, zscale and tonemap). Install Python dependencies with `python -m pip install -r requirements.txt`. For Intro 03 use Windows fonts including Bodoni MT Black, Georgia Bold Italic and Segoe UI Semibold. NP4_FONTS can point to that directory. The old Intro 02 tools instead expect URW Base35 or Windows Arial.

## Historical widescreen test

These scripts predate the [reviewed brief](../INTRO.md). They do not implement the current mix, credit placement, camera timing or typography. See the [comparison plan](../REVIEW.md) before choosing a test.

Set NP4_BYLINE locally to the byline including “by”. Use a fresh private output directory. The integrated review uses the Windows fonts below and outputs a 960×540 SDR video, mix and five stereo stems. Substitute private source paths in order.

```text
python render/wide.py assets/piano.mov assets/band.mov assets/curtain.mov assets/song.mp3 renders/wide
```

The previous portrait scripts and their timing assumptions are retained for reference only.

## Previous Intro 03 B • portrait

Set NP4_CREDIT locally to the full confirmed byline. It defaults to “Shot on iPhone”. Supply paths in this order, substituting the private filenames.

```text
python render/cut03.py assets/hair.mov assets/piano.mov assets/band.mov assets/curtain.mov assets/song.mp3 renders/Intro-03-B.mp4
```

Use a new output name for each pass. FFmpeg overwrites its target. The review assumes the specific sources and orientations in INTRO.md. Frame 112 starts piano, 323 starts trumpet and 511 starts the curtain and song. The last 12 trumpet frames dissolve. Recheck the anchors in cut03.py if timing changes. The projection uses hand-keyed motion and live fold displacement. It does not solve a full deformation mesh.

## Intro 03 • private stills

Run `python render/curtain_stills.py assets/curtain.mov renders/curtain03` on the original landscape SDR source. The three PNGs use the Windows fonts in LOOKS. Use `--fonts` for a different directory containing those files. The script samples one frame and estimates warp and density from its luminance. It has no temporal tracking.

The default SDR, HLG and PQ routes remain available. For these particular bright HLG shots, test `media.video(path, start, count, hlg_npl=350)` for piano and `hlg_npl=450` for trumpet. These optional zscale trims use a fixed Mobius peak of 10. At 1.10 s and 1.70 s respectively, the share of pixels with all RGB channels at least 250 fell from 16.8% to 0.7% and 38.9% to 0.25% on sampled frames. H.264 samples from all four sources passed the Rec.709 check. Review moving shots before locking the grade.

## Intro 02 • historical tests only

The commands below describe the old edit. Do not use this cut as Intro 03.

- `python render/study.py` makes a six-second synthetic title test with a temporary score.
- `python render/test_edit.py` generates test inputs in a temp directory and checks the edit. No private media needed.
- `python render/media.py assets/piano.mov assets/band.mov assets/curtain.mov` reports early frame tags. Pass the haircut path too for inspection only.
- Copy example.json to cut.local.json and replace **all** sample cues with actual source seconds. Set the piano in/out around the stare and playing. Start the band on the trumpet and end at least 0.36 s after the whisper. Set post_fall just past the first clean frame to hold. Place song_in before song_reveal so the song enters during the curtain and has 3.1 seconds available after the cue.
- `python render/cut.py cut.local.json` writes renders/Intro02-A.mp4. Review framing, whisper, fall and mix by ear and eye. Retain verified nonprivate cue times in the repo after review. Keep paths and credit private.

This inexpensive review path center-crops to 540×960 at 30 fps. It holds the post-fall texture beneath the animated lettering. The audio uses level estimates and a short gain ride on the whole whisper interval. There is no source isolation. The mix needs an actual listening pass.

HLG/PQ BT.2020 inputs use linear light, BT.709 primaries and Mobius tone mapping. Compatible DV profile 8 base layers are used without dynamic metadata. Unknown DV profiles stop the render. Untagged ordinary video is provisionally treated as SDR. Inspect uncertain tags and compare decoded frames before approving color. A player badge and burned-in pixels require different diagnoses. Inspect the same moment in a decoded frame and in the player. Only a badge absent in decoded pixels can be addressed solely through playback or metadata changes.

Raw RGB separates input and output streams. The H.264 SDR encoder explicitly sets limited range and BT.709 tags. FFprobe checks stream and early frame data. Do final playback checks on the intended iPhone and speaker.
