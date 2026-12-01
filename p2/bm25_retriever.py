import re
from rank_bm25 import BM25Okapi


class BM25Retriever:

    def __init__(self, indexer):
        self.indexer = indexer
        self.store = indexer.store
        self.sync_marker = indexer.hash_file

        self.documents = []
        self.metadata = []
        self.ids = []
        self.bm25 = None

        self.last_sync_time = None
        self.build_index()

    def tokenize(self, text):
        return re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*|\d+", text.lower())

    def build_index(self):
        data = self.store.get_all_chunks()

        self.documents = data["documents"]
        self.metadata = data["metadatas"]
        self.ids = data["ids"]

        tokenized_documents = [
            self.tokenize(document)
            for document in self.documents
        ]

        if tokenized_documents:
            self.bm25 = BM25Okapi(tokenized_documents)
        self.last_sync_time = self.get_sync_time()

    def retrieve(self, query, top_k=5):

        self.refresh_if_needed()
        if self.bm25 is None:
            return []

        query_tokens = self.tokenize(query)

        scores = self.bm25.get_scores(query_tokens)

        ranked_indices = sorted(
            range(len(scores)),
            key=lambda i: scores[i],
            reverse=True
        )

        results = []

        for i in ranked_indices[:top_k]:

            if scores[i] <= 0:
                continue

            results.append({
                "id": self.ids[i],
                "content": self.documents[i],
                "metadata": self.metadata[i],
                "score": float(scores[i])
            })

        return results
    
    def get_sync_time(self):
        if not self.sync_marker.exists():
            return None

        return self.sync_marker.stat().st_mtime_ns
    
    def refresh_if_needed(self):

        current_sync_time = self.get_sync_time()

        if current_sync_time != self.last_sync_time:
            print("Codebase changed. Refreshing BM25 index...")
            self.build_index()