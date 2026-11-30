import json
from pathlib import Path
from chunker import extract_chunks
from embedder import CodeEmbedder
from vector_store import CodeVectorStore
from file_tracker import calculate_file_hash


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

        print(f"Indexed {len(chunks)} chunks")

    def sync_directory(self, target_dir):
        target_dir = Path(target_dir).resolve()

        # Find all current Python files
        current_files = {
            str(path.resolve())
            for path in target_dir.rglob("*.py")
            if path.is_file()
        }

        # Find previously indexed files that were deleted
        previously_indexed = set(self.file_hashes.keys())
        deleted_files = previously_indexed - current_files

        # Remove chunks and hashes for deleted files
        for file_path in deleted_files:
            print(f"Deleted: {file_path}")

            self.store.delete_file_chunks(file_path)
            del self.file_hashes[file_path]

        # Index new or modified files
        for file_path in sorted(current_files):
            self.index_file(file_path)

        # Persist hash changes, including deletions
        self.save_hashes()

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


