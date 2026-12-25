"""Bounded background metadata work; no Qt calls, no shutdown wait."""
import logging
import queue
import threading

_tasks = queue.Queue()
_lock = threading.Lock()
_started = False


def _worker():
    while True:
        task = _tasks.get()
        try:
            task()
        except Exception:
            logging.exception("Media metadata probe failed")
        finally:
            _tasks.task_done()
            del task


def submit_probe(task):
    """Run at most four probes concurrently, including across dialogs."""
    global _started
    with _lock:
        if not _started:
            for index in range(4):
                threading.Thread(target=_worker, daemon=True,
                                 name=f"lme-probe-{index}").start()
            _started = True
    _tasks.put(task)


def displayed_size(data):
    """Size of the first real video stream as FFmpeg presents it to filters.

    FFmpeg applies the display matrix (phone videos) and the EXIF orientation
    (photos) before any filter runs, so the coded size has its sides swapped
    for quarter turns. Videos carry the rotation on the stream, still images
    only on the decoded frame.
    """
    for stream in data.get("streams") or []:
        if stream.get("codec_type", "video") != "video":
            continue
        if (stream.get("disposition") or {}).get("attached_pic"):
            continue
        try:
            width = int(stream.get("width") or 0)
            height = int(stream.get("height") or 0)
        except (TypeError, ValueError):
            return None
        if width <= 0 or height <= 0:
            return None
        rotation = _rotation(stream)
        if rotation is None:
            rotation = _rotation((data.get("frames") or [{}])[0])
        return (height, width) if (rotation or 0) % 180 == 90 else (width, height)
    return None


def _rotation(entry):
    for side_data in entry.get("side_data_list") or []:
        if "rotation" in side_data:
            try:
                return int(round(float(side_data["rotation"])))
            except (TypeError, ValueError, OverflowError):
                return None
    return None
