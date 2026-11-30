from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from indexer import CodeIndexer


class CodeChangeHandler(FileSystemEventHandler):

    def __init__(self, indexer):
        self.indexer = indexer

    def on_modified(self, event):
        if event.is_directory:
            return

        path = Path(event.src_path)

        if path.suffix == ".py":
            print(f"Modified: {path}")
            self.indexer.index_file(path)

    def on_created(self, event):
        if event.is_directory:
            return

        path = Path(event.src_path)

        if path.suffix == ".py":
            print(f"Created: {path}")
            self.indexer.index_file(path)

    def on_deleted(self, event):
        if event.is_directory:
            return

        path = str(Path(event.src_path).resolve())

        if path.endswith(".py"):
            print(f"Deleted: {path}")
            self.indexer.store.delete_file_chunks(path)
            self.indexer.file_hashes.pop(path, None)
            self.indexer.save_hashes()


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

    try:
        while True:
            import time
            time.sleep(1)

    except KeyboardInterrupt:
        observer.stop()

    observer.join()


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[1]
    target_dir = project_root / "demo_app"

    watch_directory(target_dir)