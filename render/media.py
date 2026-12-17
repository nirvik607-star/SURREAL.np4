"""Decode to a clean SDR RGB boundary. Never stream-copy source side data."""

import json
import subprocess as sp
from pathlib import Path

W, H, FPS, SR = 540, 960, 30, 48000


def probe(path):
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "V:0",
        "-read_intervals",
        "%+#12",
        "-show_streams",
        "-show_frames",
        "-of",
        "json",
        str(path),
    ]
    info = json.loads(sp.check_output(cmd))
    if not info.get("streams") or not info.get("frames"):
        raise ValueError(f"Cannot decode a video frame in {path}")
    stream = info["streams"][0]
    for key in ("color_space", "color_primaries", "color_transfer"):
        if stream.get(key, "unknown") == "unknown":
            stream[key] = info["frames"][0].get(key, "unknown")
    stream["side"] = [
        s for item in [stream, *info["frames"]] for s in item.get("side_data_list", [])
    ]
    return stream


def dv(s):
    return any(
        any(k in d.get("side_data_type", "").lower() for k in ("dovi", "dolby vision"))
        for d in s["side"]
    )


def conversion(s, *, hlg_npl=None):
    """Optional HLG exposure trim for reviewed shots. Keep other routes unchanged."""
    tr = s.get("color_transfer")
    profile = next((d for d in s["side"] if "dv_profile" in d), {})
    # Decode only a compatible base layer. Profile 5 uses a different color model.
    if dv(s):
        compat = (
            profile.get("dv_profile"),
            profile.get("dv_bl_signal_compatibility_id"),
        )
        base = {(8, 4): "arib-std-b67", (8, 1): "smpte2084", (8, 2): "bt709"}.get(
            compat
        )
        if not base or tr not in (None, "unknown", base):
            raise ValueError(f"Check DV base layer before editing: {compat}, {tr}")
        tr = base
    if hlg_npl is not None and (
        tr != "arib-std-b67" or type(hlg_npl) is not int or not 100 <= hlg_npl <= 1000
    ):
        raise ValueError("HLG trim requires an HLG source and an integer of 100–1000")
    if tr in ("arib-std-b67", "smpte2084"):
        if s.get("color_primaries") not in ("bt2020", "unknown") or s.get(
            "color_space"
        ) not in ("bt2020nc", "unknown"):
            raise ValueError("Check nonstandard HDR primaries or matrix")
        # Hold the Mobius shoulder fixed across frames when trimming bright HLG.
        peak = ":peak=10" if hlg_npl is not None else ""
        return (
            f"zscale=pin=bt2020:min=bt2020nc:tin={tr}:t=linear:npl={hlg_npl or 100},"
            f"format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=mobius:param=0.3:desat=2{peak},"
            "zscale=t=bt709:m=bt709:r=limited,format=yuv444p10le,"
        )
    if (
        s.get("color_primaries") == "bt2020"
        or s.get("color_space") == "bt2020nc"
        or tr not in (None, "unknown", "bt709", "smpte170m", "iec61966-2-1", "bt470bg")
    ):
        raise ValueError("Ambiguous color tags. Check the source before rendering.")
    return ""


def report(path):
    s = probe(path)
    print(
        Path(path).name,
        *(
            s.get(k)
            for k in (
                "codec_name",
                "pix_fmt",
                "color_transfer",
                "color_primaries",
                "color_space",
            )
        ),
        "DV" if dv(s) else "no DV detected",
        "tone map" if conversion(s) else "SDR path",
    )


def verify(path):
    s = probe(path)
    tags = [s.get(k) for k in ("color_transfer", "color_primaries", "color_space")]
    if (
        s["codec_name"] != "h264"
        or tags != ["bt709"] * 3
        or s["pix_fmt"] != "yuv420p"
        or s.get("color_range") != "tv"
        or dv(s)
    ):
        raise ValueError("Output failed Rec.709 verification")
    report(path)


def video(path, start, count, *, hlg_npl=None):
    import numpy as np

    filt = (
        conversion(probe(path), hlg_npl=hlg_npl)
        + f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:"
        f"force_divisible_by=2:flags=lanczos,crop={W}:{H},setsar=1,format=rgb24"
    )
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-ss",
        str(start),
        "-i",
        str(path),
        "-map",
        "0:V:0",
        "-vf",
        filt,
        "-frames:v",
        str(count),
        "-f",
        "rawvideo",
        "pipe:1",
    ]
    with sp.Popen(cmd, stdout=sp.PIPE) as proc:
        for _ in range(count):
            data = proc.stdout.read(W * H * 3)
            if len(data) != W * H * 3:
                raise ValueError(f"Short video range in {path}. Check in/out points")
            yield np.frombuffer(data, np.uint8).reshape(H, W, 3)
        if proc.wait():
            raise ValueError(f"Decode failed for {path}")


def encode(frames, wav, output, *, size=(W, H)):
    # New raw RGB input is separate from camera bitstreams, metadata and DV RPU.
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{size[0]}x{size[1]}",
        "-r",
        str(FPS),
        "-i",
        "pipe:0",
        "-i",
        str(wav),
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
        "-vf",
        "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=limited",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-colorspace",
        "bt709",
        "-color_range",
        "tv",
        "-c:v",
        "libx264",
        "-crf",
        "17",
        "-preset",
        "fast",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with sp.Popen(cmd, stdin=sp.PIPE) as proc:
        for a in frames:
            proc.stdin.write(a.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise ValueError("Encode failed")
    verify(output)


if __name__ == "__main__":
    import sys

    for path in sys.argv[1:]:
        report(path)
