
class CodeRetriever:

    def __init__(self, indexer):
        self.embedder = indexer.embedder
        self.store = indexer.store

    def retrieve(self, query, top_k=3):

        query_embedding = self.embedder.embed([query])[0]

        results = self.store.search(
            query_embedding,
            n_results=top_k
        )

        retrieved_chunks = []
        
        for i in range(len(results["ids"][0])):

            distance = results["distances"][0][i]

            retrieved_chunks.append({
                "id": results["ids"][0][i],
                "content": results["documents"][0][i],
                "metadata": results["metadatas"][0][i],
                "similarity": 1 - distance
            })

        return retrieved_chunks
