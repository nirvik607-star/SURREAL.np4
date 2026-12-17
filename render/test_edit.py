"""Tiny generated fixtures exercise both HDR routes and the end-to-end edit."""

import subprocess as sp
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from cut import render
from media import SR, conversion, probe


def test():
    for tr, ident in [("arib-std-b67", 4), ("smpte2084", 1)]:
        assert "tonemap" in conversion(
            {
                "side": [
                    {
                        "side_data_type": "DOVI configuration record",
                        "dv_profile": 8,
                        "dv_bl_signal_compatibility_id": ident,
                    }
                ],
                "color_transfer": tr,
                "color_space": "bt2020nc",
                "color_primaries": "bt2020",
            }
        )
    try:
        conversion(
            {"side": [{"side_data_type": "DOVI configuration record", "dv_profile": 5}]}
        )
    except ValueError:
        pass
    else:
        raise AssertionError("Profile 5 needs separate conversion")
    with TemporaryDirectory() as temp:

        def synth(name, tr, freq):
            path = str(Path(temp) / (name + ".mov"))
            color = "bt709" if tr == "bt709" else "bt2020"
            matrix = color if color == "bt709" else "bt2020nc"
            sp.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc2=s=144x256:r=30:d=2",
                    "-f",
                    "lavfi",
                    "-i",
                    f"sine=frequency={freq}:duration=2",
                    "-vf",
                    f"format=yuv420p10le,setparams=color_primaries={color}:color_trc={tr}:colorspace={matrix}",
                    "-c:v",
                    "libx264",
                    "-c:a",
                    "pcm_s16le",
                    path,
                ],
                check=True,
            )
            assert probe(path)["color_transfer"] == tr
            return path

        song = str(Path(temp) / "song.wav")
        sp.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=165:duration=9",
                song,
            ],
            check=True,
        )
        out = Path(temp) / "proof.mp4"
        render(
            {
                "piano": synth("piano", "bt709", 330),
                "piano_in": 0,
                "piano_out": 0.8,
                "band": synth("band", "arib-std-b67", 550),
                "band_in": 0.1,
                "band_out": 1.6,
                "whisper": [0.6, 1.1],
                "curtain": synth("curtain", "smpte2084", 220),
                "curtain_in": 0,
                "post_fall": 0.8,
                "song": song,
                "song_in": 0.2,
                "song_reveal": 3.3,
            },
            out,
        )
        assert int(probe(out)["nb_frames"]) == 261
        cmd = ["ffmpeg", "-v", "error", "-ss", "8", "-i", str(out)]
        gray = sp.check_output(
            cmd + ["-frames:v", "1", "-pix_fmt", "gray", "-f", "rawvideo", "-"]
        )
        assert gray and max(gray) < 4
        pcm = sp.check_output(cmd + ["-vn", "-ar", str(SR), "-f", "f32le", "-"])
        assert np.std(np.frombuffer(pcm, "<f4")) > 0.02
        print("PASS: 261 frames, black hold with continuing music")


if __name__ == "__main__":
    test()
