"""Draw frames on several CPU cores and stream them into FFmpeg."""
import multiprocessing
import os
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

MAX_WORKERS = 4     # measured on 16 threads: more is no faster, as FFmpeg needs cores too


def ffmpeg():
    """System FFmpeg if installed, else the one bundled with imageio-ffmpeg."""
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def encode(path, frame, seconds, fps=30, workers=None):
    """Write an H.264 MP4. frame(t) returns a Pillow image for time t.

    workers: processes that draw frames; default one per CPU core, up to 4. The file
    is the same for any number. Above 1, frames are drawn out of order in separate
    processes, so frame(t) must depend only on t.

    The file gets its final name only once FFmpeg has finished cleanly.
    """
    if workers is None:
        workers = min(MAX_WORKERS, os.cpu_count() or 1)
    if workers < 1:
        raise ValueError(f"workers must be at least 1, got {workers}")
    # Drawn here to learn the size, and so that workers start with warm caches.
    first = frame(0).convert("RGB")
    times = [i / fps for i in range(round(seconds * fps))]
    part = path.with_suffix(".part.mp4")
    proc = subprocess.Popen(
        [ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{first.width}x{first.height}", "-r", str(fps), "-i", "-",
         "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", str(part)],
        stdin=subprocess.PIPE)
    try:
        if workers == 1:
            for t in times:
                proc.stdin.write(_pixels(frame, t, first.size))
        else:
            _draw_parallel(proc.stdin, frame, times, first.size, workers)
        proc.stdin.close()
    except BrokenPipeError:
        pass        # FFmpeg stopped early and has printed why
    except BaseException:
        proc.kill()
        proc.wait()
        part.unlink(missing_ok=True)
        raise
    if proc.wait():
        part.unlink(missing_ok=True)
        raise RuntimeError(f"ffmpeg failed while writing {path}")
    part.replace(path)


def _pixels(frame, t, size):
    img = frame(t).convert("RGB")
    if img.size != size:
        raise ValueError(f"frame({t:g}) is {img.size}, but frame(0) is {size}")
    return img.tobytes()


def _draw_parallel(out, frame, times, size, workers):
    """Workers draw into a ring of shared frames, which is written out in order.

    Sending frames back through a pipe instead would cost more than drawing them.
    """
    length = size[0] * size[1] * 3
    slots = min(2 * workers, len(times))
    # Forking is quick and takes any function, but is only safe on Linux.
    ctx = multiprocessing.get_context("fork" if sys.platform == "linux" else "spawn")
    shared = ctx.RawArray("B", max(1, slots * length))
    view = memoryview(shared).cast("B")
    pool = ProcessPoolExecutor(workers, ctx, _start_worker, (frame, size, shared))
    try:
        jobs = [pool.submit(_draw, times[i], i) for i in range(slots)]
        for i in range(len(times)):
            jobs[i % slots].result()
            at = i % slots * length
            out.write(view[at:at + length])
            if i + slots < len(times):
                # This slot is free again.
                jobs[i % slots] = pool.submit(_draw, times[i + slots], i % slots)
    finally:
        pool.shutdown(cancel_futures=True)


def _start_worker(*setup):
    global _setup
    _setup = setup


def _draw(t, slot):
    frame, size, shared = _setup
    data = _pixels(frame, t, size)
    memoryview(shared).cast("B")[slot * len(data):(slot + 1) * len(data)] = data
