"""Stream frames into FFmpeg."""
import shutil
import subprocess


def ffmpeg():
    """System FFmpeg if installed, else the one bundled with imageio-ffmpeg."""
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def encode(path, frame, seconds, fps=30):
    """Write an H.264 MP4. frame(t) returns a Pillow image for time t.

    The file gets its final name only once FFmpeg has finished cleanly.
    """
    first = frame(0).convert("RGB")
    part = path.with_suffix(".part.mp4")
    proc = subprocess.Popen(
        [ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{first.width}x{first.height}", "-r", str(fps), "-i", "-",
         "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", str(part)],
        stdin=subprocess.PIPE)
    for i in range(round(seconds * fps)):
        img = first if i == 0 else frame(i / fps).convert("RGB")
        proc.stdin.write(img.tobytes())
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError(f"ffmpeg failed while writing {path}")
    part.replace(path)
