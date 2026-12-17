# Intro renderer

Run from repo root with Python 3.10+, FFmpeg and FFprobe (tested with FFmpeg 7.1, libx264, zscale and tonemap). Install Python dependencies with `python -m pip install -r requirements.txt`. Set NP4_FONTS to a URW Base35 directory with NimbusSansNarrow-Bold.otf and NimbusSans-Regular.otf or use Windows Arial fallback. NP4_CREDIT overrides the default “Shot on iPhone” locally. Confirm the byline before using it.

- `python render/study.py` makes a six-second synthetic title test with a temporary score.
- `python render/test_edit.py` generates test inputs in a temp directory and checks the edit. No private media needed.
- `python render/media.py assets/IMG_9478.MOV assets/IMG_9179.MOV assets/IMG_9534.MOV` reports early frame tags. Pass the haircut path too for inspection only.
- Copy example.json to cut.local.json and replace **all** sample cues with actual source seconds. Set the piano in/out around the stare and playing. Start the band on the trumpet and end at least 0.36 s after the whisper. Set post_fall just past the first clean frame to hold. Place song_in before song_reveal so the song enters during the curtain and has 3.1 seconds available after the cue.
- `python render/cut.py cut.local.json` writes renders/Intro02-A.mp4. Review framing, whisper, fall and mix by ear and eye. Retain verified nonprivate cue times in the repo after review. Keep paths and credit private.

This inexpensive review path center-crops to 540×960 at 30 fps. It holds the post-fall texture beneath the animated lettering. The audio uses level estimates and a short gain ride on the whole whisper interval. There is no source isolation. The mix needs an actual listening pass.

HLG/PQ BT.2020 inputs use linear light, BT.709 primaries and Mobius tone mapping. Compatible DV profile 8 base layers are used without dynamic metadata. Unknown DV profiles stop the render. Untagged ordinary video is provisionally treated as SDR. Inspect uncertain tags and compare decoded frames before approving color. A player badge and burned-in pixels require different diagnoses. Inspect the same moment in a decoded frame and in the player. Only a badge absent in decoded pixels can be addressed solely through playback or metadata changes.

Raw RGB separates input and output streams. The H.264 SDR encoder explicitly sets limited range and BT.709 tags. FFprobe checks stream and early frame data. Do final playback checks on the intended iPhone and speaker.
