
from sentence_transformers import SentenceTransformer
import numpy as np


class CodeEmbedder:

    def __init__(self):
        self.model = SentenceTransformer(
            "sentence-transformers/all-MiniLM-L6-v2"
        )

    def embed(self, texts):
        """
        Convert a list of text chunks into numerical vectors.
        """

        embeddings = self.model.encode(
            texts,
            normalize_embeddings=True
        )

        return embeddings

    def similarity(self, vector_a, vector_b):
        """
        Calculate cosine similarity.
        """

        return float(np.dot(vector_a, vector_b))
