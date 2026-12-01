class HybridRetriever:

    def __init__(self, vector_retriever, bm25_retriever):
        self.vector_retriever = vector_retriever
        self.bm25_retriever = bm25_retriever

    def retrieve(self, query, top_k=5):

        candidate_k = max(top_k * 3, 10)

        vector_results = self.vector_retriever.retrieve(
            query, top_k=candidate_k
        )

        bm25_results = self.bm25_retriever.retrieve(
            query, top_k=candidate_k
        )

        combined = {}
        k = 60

        for rank, result in enumerate(vector_results, start=1):
            chunk_id = result["id"]

            combined[chunk_id] = {
                **result,
                "vector_rank": rank,
                "bm25_rank": None,
                "rrf_score": 1 / (k + rank)
            }

        for rank, result in enumerate(bm25_results, start=1):
            chunk_id = result["id"]

            if chunk_id in combined:
                combined[chunk_id]["bm25_rank"] = rank
                combined[chunk_id]["rrf_score"] += 1 / (k + rank)
            else:
                combined[chunk_id] = {
                    **result,
                    "vector_rank": None,
                    "bm25_rank": rank,
                    "rrf_score": 1 / (k + rank)
                }

        ranked_results = sorted(
            combined.values(),
            key=lambda item: item["rrf_score"],
            reverse=True
        )

        return ranked_results[:top_k]