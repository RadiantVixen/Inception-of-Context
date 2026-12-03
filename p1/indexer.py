import json
from pathlib import Path
from .embedder import CodeEmbedder
from .chunker import extract_chunks
from .vector_store import CodeVectorStore
from .file_tracker import calculate_file_hash
from events import event_manager

class CodeIndexer:
    def __init__(self):
        self.embedder = CodeEmbedder()
        self.store = CodeVectorStore()

        project_root = Path(__file__).resolve().parents[1]
        self.hash_file = project_root / "data" / "file_hashes.json"

        self.hash_file.parent.mkdir(parents=True, exist_ok=True)

        if self.hash_file.exists():
            self.file_hashes = json.loads(
                self.hash_file.read_text()
            )
        else:
            self.file_hashes = {}

    def save_hashes(self):
        self.hash_file.write_text(
            json.dumps(self.file_hashes, indent=4)
        )

    def index_file(self, file_path):
        file_path = Path(file_path).resolve()
        path = str(file_path)

        try:
            current_hash = calculate_file_hash(file_path)

            if self.file_hashes.get(path) == current_hash:
                print(f"Unchanged: {path}")
                return

            print(f"Indexing: {path}")

            self.store.delete_file_chunks(path)

            chunks = extract_chunks(file_path)

            if chunks:
                texts = [chunk["content"] for chunk in chunks]
                embeddings = self.embedder.embed(texts)

                self.store.add_chunks(chunks, embeddings)

            self.file_hashes[path] = current_hash
            self.save_hashes()
        except Exception as error:
            event_manager.record(
                "p1",
                "file.index_failed",
                {
                    "path": path,
                    "error_type": type(error).__name__
                }
            )
            raise

        print(f"Indexed {len(chunks)} chunks")
        event_manager.record(
            "p1",
            "file.indexed",
            {
                "path": path,
                "chunks": len(chunks)
            }
        )


    def sync_directory(self, target_dir):
        target_dir = Path(target_dir).resolve()
        event_manager.record(
            "p1",
            "workspace.sync_started",
            {"path": str(target_dir)}
        )

        current_files = {
            str(path.resolve())
            for path in target_dir.rglob("*.py")
            if path.is_file()
            and not path.is_symlink()
            and not any(part in {
                ".git", ".venv", "venv", "__pycache__",
                "node_modules", ".idea", ".pytest_cache",
                "build", "dist"
            } for part in path.parts)
        }

        previously_indexed = {
            path for path in self.file_hashes
            if Path(path).is_relative_to(target_dir)
        }

        deleted_files = previously_indexed - current_files

        for file_path in deleted_files:
            self.store.delete_file_chunks(file_path)
            del self.file_hashes[file_path]
            event_manager.record(
                "p1",
                "file.deleted",
                {"path": file_path}
            )

        for file_path in sorted(current_files):
            self.index_file(file_path)

        self.save_hashes()
        event_manager.record(
            "p1",
            "workspace.sync_completed",
            {
                "path": str(target_dir),
                "files": len(current_files),
                "deleted_files": len(deleted_files),
                "chunks": self.store.count()
            }
        )
        print("Synchronization complete!")


    def get_indexing_stats(self):
        chunks = self.store.get_all_chunks()

        files = set()

        for metadata in chunks["metadatas"]:
            files.add(metadata["file_path"])

        return {
            "total_files": len(files),
            "total_chunks": self.store.count(),
            "files": sorted(files)
        }
