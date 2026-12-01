import chromadb
from pathlib import Path


class CodeVectorStore:

    def __init__(self):
        project_root = Path(__file__).resolve().parents[1]
        db_path = project_root / "data" / "chroma_db"

        self.client = chromadb.PersistentClient(
            path=str(db_path)
        )

        self.collection = self.client.get_or_create_collection(
            name="code_chunks",
            metadata={"hnsw:space": "cosine"}
        )

    def add_chunks(self, chunks, embeddings):
        ids = []
        documents = []
        metadatas = []

        for chunk in chunks:
            chunk_id = (
                f"{chunk['file_path']}:"
                f"{chunk['name']}:"
                f"{chunk['start_line']}"
            )

            ids.append(chunk_id)
            documents.append(chunk["content"])

            metadatas.append({
                "name": chunk["name"],
                "type": chunk["type"],
                "file_path": chunk["file_path"],
                "start_line": chunk["start_line"],
                "end_line": chunk["end_line"]
            })

        self.collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings.tolist(),
            metadatas=metadatas
        )

    def search(self, query_embedding, n_results=3):
        return self.collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=n_results
        )

    def count(self):
        return self.collection.count()
    
    def delete_file_chunks(self, file_path):
        self.collection.delete(
            where={"file_path": str(file_path)}
        )

    def get_all_chunks(self):
        return self.collection.get(
            include=["documents", "metadatas"]
        )
    

    def find_symbol(self, symbol_name):
        return self.collection.get(
            where={"name": symbol_name},
            include=["documents", "metadatas"]
        )

