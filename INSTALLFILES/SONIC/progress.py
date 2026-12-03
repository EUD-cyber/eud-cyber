"""Console progress for slow transfers and tasks, including stalled reads."""
import threading
import time


def duration(seconds):
    minutes, seconds = divmod(max(0, int(seconds)), 60)
    hours, minutes = divmod(minutes, 60)
    return f'{hours:02}:{minutes:02}:{seconds:02}'


class Progress:
    def __init__(self, label, total=None, *, activity=False, interval=5):
        self.label = label
        self.total = total if total is not None and total > 0 else None
        self.activity = activity
        self.interval = interval
        self.done = 0
        self.started = self.updated = time.monotonic()
        self.lock = threading.Lock()
        self.stop = threading.Event()

    def advance(self, count):
        with self.lock:
            self.done += count
            self.updated = time.monotonic()

    def line(self, now, status=''):
        elapsed = max(0, now - self.started)
        prefix = f'{self.label}: '
        if self.activity:
            details = {'finished': 'task completed', 'failed': 'task stopped'}.get(status, 'waiting for task to finish')
        else:
            rate = self.done / elapsed if elapsed > 0 else 0
            details = f'{self.done / 1024**2:.1f} MiB'
            if self.total:
                percent = min(100, self.done * 100 / self.total)
                details = f'{percent:.1f}% | {details} / {self.total / 1024**2:.1f} MiB'
            details += f' | {rate / 1024**2:.1f} MiB/s'
            if self.total and rate > 0 and self.done < self.total:
                details += f' | ETA {duration((self.total - self.done) / rate)}'
            if not status and now - self.updated >= 10:
                details += f' | no new data for {int(now - self.updated)}s'
        return prefix + details + f' | elapsed {duration(elapsed)}' + (f' | {status}' if status else '')

    def report(self, status=''):
        with self.lock:
            print(self.line(time.monotonic(), status), flush=True)

    def heartbeat(self):
        while not self.stop.wait(self.interval):
            self.report()

    def __enter__(self):
        self.report()
        self.worker = threading.Thread(target=self.heartbeat, daemon=True)
        self.worker.start()
        return self

    def __exit__(self, kind, value, traceback):
        self.stop.set()
        self.worker.join()
        self.report('finished' if kind is None else 'failed')


def copy_stream(source, target, label, total=None):
    with Progress(label, total) as progress:
        while chunk := source.read(1024 * 1024):
            target.write(chunk)
            progress.advance(len(chunk))
        if total is not None and total > 0 and progress.done != total:
            raise OSError('Incomplete transfer: received size differs from Content-Length / file size')
