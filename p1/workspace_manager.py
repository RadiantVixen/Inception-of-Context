
import threading
from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer
from events import event_manager


IGNORED_DIRS = {
    ".git", ".venv", "venv", "__pycache__",
    "node_modules", ".idea", ".pytest_cache",
    "build", "dist"
}


class WorkspaceEventHandler(FileSystemEventHandler):
    def __init__(self, manager):
        self.manager = manager

    def _index(self, path):
        path = Path(path)

        if path.suffix != ".py" or not path.is_file():
            return

        if any(part in IGNORED_DIRS for part in path.parts):
            return

        with self.manager.lock:
            self.manager.indexer.index_file(path)

    def _delete(self, path):
        path = str(Path(path).resolve())

        with self.manager.lock:
            self.manager.indexer.store.delete_file_chunks(path)
            self.manager.indexer.file_hashes.pop(path, None)
            self.manager.indexer.save_hashes()
            event_manager.record(
                "p1",
                "file.deleted",
                {"path": path}
            )

    def on_created(self, event):
        if not event.is_directory:
            self._index(event.src_path)

    def on_modified(self, event):
        if not event.is_directory:
            self._index(event.src_path)

    def on_deleted(self, event):
        if not event.is_directory:
            self._delete(event.src_path)

    def on_moved(self, event):
        if event.is_directory:
            return

        self._delete(event.src_path)
        self._index(event.dest_path)


class WorkspaceManager:
    def __init__(self, indexer, workspace_root="/workspaces"):
        self.indexer = indexer
        self.root = Path(workspace_root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

        self.selected_path = None
        self.observer = None
        self.lock = threading.RLock()

    def resolve_path(self, relative_path=""):
        candidate = (self.root / relative_path).resolve()

        if not candidate.is_relative_to(self.root):
            raise ValueError("Path is outside the allowed workspace")

        if not candidate.is_dir():
            raise ValueError("Directory does not exist")

        return candidate

    def list_directories(self, relative_path=""):
        directory = self.resolve_path(relative_path)

        return [
            {
                "name": child.name,
                "path": str(child.relative_to(self.root))
            }
            for child in sorted(directory.iterdir())
            if child.is_dir()
            and not child.is_symlink()
            and child.name not in IGNORED_DIRS
        ]

    def stop_watcher(self):
        if self.observer is not None:
            self.observer.stop()
            self.observer.join()
            self.observer = None
            event_manager.record(
                "p1",
                "watcher.stopped",
                {
                    "workspace": (
                        str(self.selected_path.relative_to(self.root))
                        if self.selected_path else None
                    )
                }
            )

    def remove_previous_index(self):
        if self.selected_path is None:
            return

        previous = self.selected_path

        old_files = [
            path for path in self.indexer.file_hashes
            if Path(path).is_relative_to(previous)
        ]

        for path in old_files:
            self.indexer.store.delete_file_chunks(path)
            del self.indexer.file_hashes[path]

        self.indexer.save_hashes()

    def select_workspace(self, relative_path):
        target = self.resolve_path(relative_path)

        self.stop_watcher()

        with self.lock:
            if self.selected_path != target:
                self.remove_previous_index()

            self.selected_path = target

            self.indexer.sync_directory(target)

            handler = WorkspaceEventHandler(self)
            self.observer = Observer()
            self.observer.schedule(
                handler,
                str(target),
                recursive=True
            )
            self.observer.start()

            event_manager.record(
                "p1",
                "watcher.started",
                {
                    "workspace": str(target.relative_to(self.root)),
                    "chunks": self.indexer.store.count()
                }
            )

            return {
                "selected": str(target.relative_to(self.root)),
                "chunks": self.indexer.store.count(),
                "status": "watching"
            }

    def get_status(self):
        return {
            "workspace": (
                str(self.selected_path.relative_to(self.root))
                if self.selected_path else None
            ),
            "watching": (
                self.observer is not None
                and self.observer.is_alive()
            )
        }

    def shutdown(self):
        self.stop_watcher()
