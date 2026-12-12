"""Bounded producer for local analysis. Disconnects cancel at the next checkpoint."""

import asyncio
import json
from queue import Full, Queue
from threading import Event, Thread
from .media import analyse
from .audio_view import pack


class Cancelled(Exception):
    pass


async def messages(file, claims, public, ai, local_ai=True, offline=False):
    queue = Queue(maxsize=2)
    stopped = Event()

    def send(item):
        while not stopped.is_set():
            try:
                queue.put(item, timeout=0.2)
                return
            except Full:
                pass
        raise Cancelled

    def update(percent, label, samples=None):
        if samples is None:
            send(dict(percent=percent, label=label))
            return
        size = 16000 * 16
        for start in range(0, len(samples), size):
            send(
                dict(
                    percent=94 + 6 * start / len(samples),
                    label=label,
                    start=start,
                    length=len(samples),
                    part=pack(samples[start : start + size]),
                )
            )

    def work():
        with file:
            try:
                result = analyse(
                    file, claims, public, ai, progress=update, local_ai=local_ai, offline=offline
                )
                send(dict(result=result))
            except Cancelled:
                return
            except Exception as exc:
                import traceback

                traceback.print_exc()
                if not stopped.is_set():
                    send(
                        dict(
                            error=str(exc)
                            if isinstance(exc, ValueError)
                            else "Analysis failed. Check local model files and disk space."
                        )
                    )

    Thread(target=work, daemon=True).start()
    try:
        while True:
            item = await asyncio.to_thread(queue.get)
            yield json.dumps(item, allow_nan=False) + "\n"
            if "error" in item or "result" in item:
                break
    finally:
        stopped.set()
        try:
            queue.put_nowait(None)
        except Full:
            pass
