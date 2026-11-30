from p1.embedder import CodeEmbedder

embedder = CodeEmbedder()

texts = [
    "Function that adds two numbers",
    "Function that divides two numbers",
    "Function that validates numeric inputs"
]

# Generate embeddings
vectors = embedder.embed(texts)

print("Embedding shape:", vectors.shape)

# Compare the first two vectors
similarity = embedder.similarity(
    vectors[0],
    vectors[1]
)

print("Similarity:", similarity)

# Embed a question
query = "Where can I perform division?"

query_vector = embedder.embed([query])[0]

# Compare question against all chunks
for text, vector in zip(texts, vectors):

    score = embedder.similarity(query_vector, vector)

    print(f"{score:.4f} | {text}")