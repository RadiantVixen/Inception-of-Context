from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from .indexer import CodeIndexer
from threading import Timer, Lock
from events import event_manager

class CodeChangeHandler(FileSystemEventHandler):

    def __init__(self, indexer, delay=1.0):
        self.indexer = indexer
        self.delay = delay
        self.timers = {}
        self.lock = Lock()

    def schedule_indexing(self, path):

        path = str(Path(path).resolve())

        if not path.endswith(".py"):
            return

        with self.lock:
            if path in self.timers:
                self.timers[path].cancel()

            timer = Timer(
                self.delay,
                self.process_file,
                args=[path]
            )

            self.timers[path] = timer
            timer.start()

    def process_file(self, path):

        try:
            print(f"Processing: {path}")
            self.indexer.index_file(path)

        except FileNotFoundError:
            print(f"File no longer exists: {path}")

        finally:
            with self.lock:
                self.timers.pop(path, None)

    def on_modified(self, event):
        if not event.is_directory:
            self.schedule_indexing(event.src_path)

    def on_created(self, event):
        if not event.is_directory:
            self.schedule_indexing(event.src_path)

    def on_moved(self, event):
        if event.is_directory:
            return

        old_path = str(Path(event.src_path).resolve())
        new_path = str(Path(event.dest_path).resolve())

        with self.lock:
            timer = self.timers.pop(old_path, None)

            if timer:
                timer.cancel()

        if old_path.endswith(".py"):
            self.indexer.store.delete_file_chunks(old_path)
            self.indexer.file_hashes.pop(old_path, None)
            event_manager.record(
                "p1",
                "file.deleted",
                {"path": old_path}
            )

        if new_path.endswith(".py") and Path(new_path).is_file():
            self.schedule_indexing(new_path)

        self.indexer.save_hashes()

    def on_deleted(self, event):
        if event.is_directory:
            return

        path = str(Path(event.src_path).resolve())

        with self.lock:
            timer = self.timers.pop(path, None)
            if timer:
                timer.cancel()

        if path.endswith(".py"):
            self.indexer.store.delete_file_chunks(path)
            self.indexer.file_hashes.pop(path, None)
            self.indexer.save_hashes()
            event_manager.record(
                "p1",
                "file.deleted",
                {"path": path}
            )

def watch_directory(target_dir):

    target_dir = Path(target_dir).resolve()

    indexer = CodeIndexer()

    # Initial synchronization
    indexer.sync_directory(target_dir)

    handler = CodeChangeHandler(indexer)

    observer = Observer()
    observer.schedule(handler, str(target_dir), recursive=True)

    observer.start()

    print(f"Watching: {target_dir}")
    event_manager.record(
        "p1",
        "watcher.started",
        {"workspace": str(target_dir)}
    )

    try:
        while True:
            import time
            time.sleep(1)

    except KeyboardInterrupt:
        observer.stop()

    observer.join()
    event_manager.record(
        "p1",
        "watcher.stopped",
        {"workspace": str(target_dir)}
    )


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[1]
    target_dir = project_root / "demo_app"

    watch_directory(target_dir)
