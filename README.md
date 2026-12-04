# Sentence-BERT Encoding Pipeline
## From Raw Text to Semantic Embeddings — Step by Step

## 1. Introduction

Sentence-BERT (SBERT), implemented through the Sentence-Transformers library, is a framework for transforming text into dense numerical vectors called **semantic embeddings**.

These vectors represent the meaning of sentences, paragraphs, or code chunks in a continuous vector space.

The objective is to produce representations where semantically similar inputs tend to have similar vectors, making it possible to compare their meanings mathematically.

For example:

- "Calculate the sum of two numbers."
- "Add two integers together."

Although these sentences use different words, they express similar meanings. A good sentence embedding model should produce relatively close vectors for them.

This is particularly useful for applications such as:

- Semantic search
- Retrieval-Augmented Generation (RAG)
- Document similarity
- Clustering
- Information retrieval
- Code search

In our **Inception-of-Context** project, we use `all-MiniLM-L6-v2` to encode source-code chunks and user questions into vectors that can be compared during retrieval.

---

# 2. The Complete Encoding Pipeline

The encoding process transforms raw text into one fixed-dimensional vector.

The general pipeline is:

```text
                 RAW TEXT
                     |
                     v
              TOKENIZATION
                     |
                     v
                TOKEN IDs
                     |
                     v
          TOKEN EMBEDDING LOOKUP
                     |
                     v
        INITIAL TOKEN REPRESENTATIONS
                     |
                     v
        POSITIONAL INFORMATION
                     |
                     v
             TRANSFORMER
               ENCODER
                     |
                     v
       CONTEXTUALIZED TOKEN VECTORS
                     |
                     v
                 POOLING
                     |
                     v
          SENTENCE REPRESENTATION
                     |
                     v
             NORMALIZATION
                     |
                     v
           FINAL EMBEDDING VECTOR
                384 dimensions
```

The six main conceptual operations are:

1. Tokenization
2. Initial token embeddings
3. Self-attention
4. Transformer layers
5. Pooling
6. Normalization

There are also important internal operations, such as positional embeddings, attention masks, residual connections, and feed-forward networks.

Let's understand each operation and why it exists.

---

# 3. Step 1 — Tokenization

## 3.1 What is tokenization?

Tokenization is the process of converting raw text into smaller units called **tokens**.

A token can represent:

- A complete word
- Part of a word
- A punctuation mark
- A special token

Modern Transformer models generally use subword tokenization rather than simply splitting text by spaces.

For example:

```text
Input:
"Calculate the sum of two numbers."
```

A tokenizer might produce:

```text
["Calculate", "the", "sum", "of", "two", "numbers", "."]
```

The exact tokenization depends on the model's vocabulary and tokenizer.

An uncommon word might be split into multiple subword tokens.

## 3.2 Why do we need tokenization?

Neural networks operate on numerical values, not raw strings.

Tokenization converts text into tokens, and each token is assigned an integer ID from a predefined vocabulary.

Example:

| Token | Token ID |
|---|---:|
| Calculate | 15234 |
| the | 1996 |
| sum | 7680 |
| of | 1997 |
| two | 2048 |
| numbers | 3146 |

These IDs are only identifiers.

They do not represent the meaning of the words, and their numerical order has no semantic significance.

The output is a sequence of integers:

```python
[15234, 1996, 7680, 1997, 2048, 3146]
```

## 3.3 Special tokens

Transformer tokenizers can introduce special tokens.

For example, BERT-family models commonly use:

- `[CLS]`: classification or sequence-level special token.
- `[SEP]`: separator token.
- `[PAD]`: padding token.
- `[UNK]`: unknown token.

A simplified sequence might look like:

```text
[CLS] Calculate the sum of two numbers . [SEP]
```

These special tokens are part of the model's input format.

## 3.4 Padding and truncation

Transformer models generally process batches of sequences.

However, different inputs can have different lengths.

For example:

```text
Sentence 1: [CLS] Calculate sum [SEP]

Sentence 2: [CLS] Calculate sum of two numbers [SEP]
```

To batch them together, the shorter sequence can be padded:

```text
Sentence 1: [CLS] Calculate sum [SEP] [PAD] [PAD]
Sentence 2: [CLS] Calculate sum of two numbers [SEP]
```

An attention mask tells the model which positions contain actual input and which are padding.

For example:

```text
Sentence 1 mask: [1, 1, 1, 1, 0, 0]
Sentence 2 mask: [1, 1, 1, 1, 1, 1]
```

Here:

- `1` means a real token.
- `0` means padding.

If an input exceeds the model's maximum sequence length, it must be truncated.

For `all-MiniLM-L6-v2`, the default maximum sequence length in Sentence-Transformers is 256 tokens.

**Result of this step:** A sequence of token IDs, usually accompanied by an attention mask.

---

# 4. Step 2 — Initial Token Embeddings

## 4.1 Why do we need embeddings?

Token IDs are identifiers, not meaningful numerical representations.

For example:

```text
"cat" -> 1523
"dog" -> 3891
"car" -> 4567
```

The IDs themselves do not tell the model that cats and dogs are more semantically related than cats and cars.

We therefore need to map each token ID into a numerical vector.

This operation is called an **embedding lookup**.

## 4.2 The embedding matrix

The model contains a learned embedding matrix:

\[
E \in \mathbb{R}^{V \times d}
\]

Where:

- \(V\) is the vocabulary size.
- \(d\) is the embedding dimension.

For `all-MiniLM-L6-v2`:

\[
d=384
\]

Its vocabulary contains approximately 30,522 entries.

Therefore, its word embedding matrix has the shape:

\[
E \in \mathbb{R}^{30522 \times 384}
\]

Each row corresponds to one token in the vocabulary.

For a token with ID \(i\), its initial embedding is:

\[
e_i=E[i]
\]

For example:

```text
Token: cat
Token ID: 1523

Embedding:
[0.12, -0.34, 0.56, ..., 0.21]
```

The vector contains 384 numerical values.

## 4.3 Are these vectors random?

Initially, neural network parameters, including embedding matrices, are usually initialized using random values drawn from suitable distributions.

However, these values do not remain random.

During model training, the embedding matrix is optimized through:

1. A training objective.
2. Loss calculation.
3. Backpropagation.
4. Gradient-based optimization.

The general parameter update is:

\[
\theta_{\text{new}} =
\theta_{\text{old}}-
\eta\nabla_{\theta}L
\]

Where:

- \(\theta\) represents model parameters.
- \(L\) is the loss function.
- \(\eta\) is the learning rate.
- \(\nabla_\theta L\) is the gradient.

Over many training examples, the model learns useful representations.

In our case, the pretrained MiniLM model already contains learned embedding parameters. We load them rather than training them from scratch.

## 4.4 Do embeddings describe predefined word features?

No.

We do not manually define features such as:

```text
cat:
- animal = 1
- vehicle = 0
- food = 0
```

Instead, the model learns numerical representations from training data.

The dimensions are not generally interpretable as individual human-defined features.

Their usefulness comes from how the complete model processes them.

## 4.5 Positional embeddings

There is another important detail.

A Transformer must know the order of tokens.

Consider:

```text
The dog bites the man.
The man bites the dog.
```

The same words appear, but their order changes the meaning.

Self-attention alone does not inherently encode sequence order.

BERT-family encoders therefore incorporate positional information.

For each token position, the model has a positional embedding.

The initial representation is approximately:

\[
X=E_{\text{token}}+E_{\text{position}}
\]

For BERT-style models, token-type embeddings may also be included where applicable.

This gives the Transformer information about both token identity and token position.

**Result of this step:** A matrix containing one initial vector for each input token.

For a sequence containing 8 tokens:

\[
X\in\mathbb{R}^{8\times384}
\]

---

# 5. Step 3 — Self-Attention

## 5.1 Why do we need self-attention?

At this point, each token has an initial numerical representation.

However, these initial representations do not yet fully incorporate the surrounding sentence.

Consider:

```text
The developer opened the file because it was corrupted.
```

What does the word "it" refer to?

It refers to "file".

To understand this relationship, a model must consider other tokens in the sentence.

Self-attention allows each token to incorporate information from other tokens.

This produces contextualized representations.

## 5.2 Query, Key and Value

For every token representation, the attention mechanism computes three vectors:

- Query (Q): What information is this token looking for?
- Key (K): What information does this token offer for matching?
- Value (V): What information can this token contribute?

They are calculated using learned weight matrices:

\[
Q=XW_Q
\]

\[
K=XW_K
\]

\[
V=XW_V
\]

Where:

- \(X\) is the input representation matrix.
- \(W_Q\), \(W_K\), and \(W_V\) are learned parameters.

These matrices are optimized during training.

## 5.3 Calculate attention scores

The model compares queries with keys.

\[
S=\frac{QK^T}{\sqrt{d_k}}
\]

Where \(d_k\) is the dimension of the key vectors.

The resulting matrix contains scores indicating how strongly each token should attend to every other token.

The division by \(\sqrt{d_k}\) helps control the magnitude of the scores.

## 5.4 Softmax

The attention scores are passed through softmax:

\[
A=\operatorname{softmax}(S)
\]

Softmax converts the scores into normalized weights.

Each row represents the attention distribution of one token over the sequence.

For example:

```text
Token: "it"

Attention weights (illustrative):

The         0.02
developer   0.04
opened      0.02
the         0.02
file        0.72
because     0.03
it          0.10
corrupted   0.05
```

The token "it" assigns a relatively high attention weight to "file".

These numbers are illustrative, not actual MiniLM attention scores.

## 5.5 Combine values

The attention weights are multiplied by the value vectors:

\[
\boxed{
Attention(Q,K,V)=
\operatorname{softmax}
\left(
\frac{QK^T}{\sqrt{d_k}}
\right)V
}
\]

The output is a new representation for each token.

Each token now incorporates information from other tokens in the sequence.

This is the fundamental purpose of self-attention.

## 5.6 Multi-head attention

Instead of using only one attention operation, Transformers use multiple attention heads.

Each head has its own learned projection matrices.

Different heads can learn different relationships between tokens.

For example, heads might learn to focus on:

- Syntactic relationships.
- Relationships between distant words.
- References between pronouns and nouns.
- Other contextual patterns.

These roles are learned, not manually assigned.

For `all-MiniLM-L6-v2`, the Transformer has:

- 6 encoder layers.
- 12 attention heads per layer.
- Hidden dimension of 384.

Each attention head has a dimension of:

\[
d_k=\frac{384}{12}=32
\]

**Result of this step:** New token representations that incorporate contextual information from the other tokens.

---

# 6. Step 4 — Transformer Encoder Layers

Self-attention is only one component of a Transformer layer.

A typical Transformer encoder layer contains:

1. Multi-head self-attention.
2. Residual connection.
3. Layer normalization.
4. Feed-forward neural network.
5. Another residual connection.
6. Another layer normalization.

The exact ordering can vary between Transformer architectures.

## 6.1 Residual connections

Residual connections allow information from the original input to flow through the network.

Conceptually:

\[
Y=X+Attention(X)
\]

This helps information and gradients propagate through deep networks.

## 6.2 Layer normalization

Layer normalization normalizes activations across their feature dimensions.

It helps stabilize the training process.

It is different from the final L2 normalization applied to our sentence embedding.

## 6.3 Feed-forward neural network

After attention, each token representation passes through a feed-forward network.

A simplified expression is:

\[
FFN(x)=W_2\sigma(W_1x+b_1)+b_2
\]

Where:

- \(W_1\) and \(W_2\) are learned matrices.
- \(b_1\) and \(b_2\) are biases.
- \(\sigma\) is a nonlinear activation function.

The feed-forward network transforms each token representation independently.

Self-attention mixes information across tokens; the feed-forward network further transforms the resulting representations.

## 6.4 Why stack multiple layers?

One layer may identify some contextual relationships.

Further layers can progressively refine these representations.

The output of one layer becomes the input to the next.

For MiniLM-L6:

```text
Initial token representations
             |
             v
      Transformer Layer 1
             |
             v
      Transformer Layer 2
             |
             v
      Transformer Layer 3
             |
             v
      Transformer Layer 4
             |
             v
      Transformer Layer 5
             |
             v
      Transformer Layer 6
             |
             v
  Contextualized token representations
```

Each layer outputs a representation for every token.

If the input contains 8 tokens:

\[
H\in\mathbb{R}^{8\times384}
\]

The output still has 8 token vectors, but these vectors are now contextualized.

**Important:** The Transformer has not yet produced one vector for the entire sentence.

That is the job of pooling.

---

# 7. Step 5 — Pooling

## 7.1 Why do we need pooling?

After the Transformer layers, we have one contextualized vector for each token.

For example:

```text
Input:
"Calculate the sum of two numbers."

Transformer output:

Token 1 -> h1 (384 dimensions)
Token 2 -> h2 (384 dimensions)
Token 3 -> h3 (384 dimensions)
Token 4 -> h4 (384 dimensions)
Token 5 -> h5 (384 dimensions)
Token 6 -> h6 (384 dimensions)
Token 7 -> h7 (384 dimensions)
Token 8 -> h8 (384 dimensions)
```

But our vector database needs one vector representing the entire sentence or code chunk.

Pooling combines the token representations into one fixed-size vector.

## 7.2 Mean pooling

The `all-MiniLM-L6-v2` Sentence-Transformers model uses mean pooling.

The basic formula is:

\[
\boxed{
v=\frac{1}{N}\sum_{i=1}^{N}h_i
}
\]

Where:

- \(h_i\) is the contextualized vector for token \(i\).
- \(N\) is the number of included tokens.
- \(v\) is the resulting sentence vector.

In practice, we use the attention mask to exclude padding tokens:

\[
\boxed{
v=
\frac{
\sum_{i=1}^{N}m_i h_i
}{
\sum_{i=1}^{N}m_i
}
}
\]

Where:

- \(m_i=1\) for a valid token.
- \(m_i=0\) for a padding token.

This ensures that padding does not affect the final representation.

## 7.3 Numerical example

For simplicity, imagine that each token has a vector with only three dimensions.

Suppose the Transformer produces:

\[
h_1=[1,2,3]
\]

\[
h_2=[2,1,4]
\]

\[
h_3=[3,3,2]
\]

Mean pooling calculates:

\[
v=\frac{h_1+h_2+h_3}{3}
\]

\[
v=
\frac{
[1,2,3]+[2,1,4]+[3,3,2]
}{3}
\]

\[
\boxed{v=[2,2,3]}
\]

We now have one vector instead of three token vectors.

In our actual model, the result has 384 dimensions.

## 7.4 Why mean pooling?

Mean pooling provides a simple way to aggregate information from all contextualized tokens.

It allows the sentence representation to incorporate information from the complete input sequence.

Other pooling methods exist:

| Pooling method | Logic |
|---|---|
| Mean pooling | Average token representations |
| Max pooling | Take the maximum value per dimension |
| CLS pooling | Use the representation of a special classification token |
| Weighted mean pooling | Combine token vectors using different weights |

The pooling strategy depends on the model architecture and training.

**Result of this step:** One fixed-size vector representing the entire input.

---

# 8. Step 6 — Normalization

## 8.1 Why normalize embeddings?

After pooling, we have one vector representing the input.

However, its magnitude can vary.

Consider:

\[
v=[3,4]
\]

Its Euclidean norm is:

\[
\|v\|_2=\sqrt{3^2+4^2}
\]

\[
\|v\|_2=5
\]

L2 normalization divides every component by the norm:

\[
\hat v=\frac{v}{\|v\|_2}
\]

Therefore:

\[
\hat v=
\left[
\frac{3}{5},
\frac{4}{5}
\right]
\]

\[
\boxed{\hat v=[0.6,0.8]}
\]

Now:

\[
\|\hat v\|_2=1
\]

The vector has unit length.

## 8.2 Why is this useful?

For normalized vectors, cosine similarity becomes equivalent to the dot product:

\[
\cos(A,B)=
\frac{A\cdot B}{\|A\|_2\|B\|_2}
\]

Since both norms are 1:

\[
\boxed{\cos(A,B)=A\cdot B}
\]

This simplifies similarity calculations.

Normalization also removes differences in vector magnitude from the cosine similarity comparison.

**Important:** Normalization does not teach the model new semantic information. It changes the scale of the final vector while preserving its direction.

---

# 9. Complete Numerical Example

Let's connect all six operations with one simplified example.

Our input:

```text
"Calculate the sum"
```

### Step 1: Tokenization

```text
["Calculate", "the", "sum"]
```

The tokenizer converts these into token IDs.

```text
[15234, 1996, 7680]
```

These IDs are illustrative.

### Step 2: Initial embeddings

The model retrieves a vector for each token from its learned embedding matrix.

For simplicity, assume 3 dimensions:

\[
e_1=[0.1,0.2,0.3]
\]

\[
e_2=[0.4,0.1,0.2]
\]

\[
e_3=[0.2,0.5,0.1]
\]

### Step 3: Self-attention

Each token calculates queries, keys, and values.

The attention mechanism determines how much information each token should receive from other tokens.

The result is a new set of contextualized representations.

### Step 4: Transformer layers

The contextualized vectors pass through multiple encoder layers.

For simplicity, suppose the final representations are:

\[
h_1=[1,2,3]
\]

\[
h_2=[2,1,4]
\]

\[
h_3=[3,3,2]
\]

These are illustrative values, not actual MiniLM outputs.

### Step 5: Mean pooling

\[
v=\frac{h_1+h_2+h_3}{3}
\]

\[
v=[2,2,3]
\]

### Step 6: Normalization

\[
\|v\|_2=\sqrt{2^2+2^2+3^2}
\]

\[
\|v\|_2=\sqrt{17}
\]

Therefore:

\[
\hat v=
\left[
\frac{2}{\sqrt{17}},
\frac{2}{\sqrt{17}},
\frac{3}{\sqrt{17}}
\right]
\]

Approximately:

\[
\boxed{
\hat v=[0.485,0.485,0.728]
}
\]

We have transformed the original text into one normalized vector.

In the actual MiniLM model, this vector contains 384 dimensions rather than 3.

---

# 10. How Does the Model Learn These Representations?

Understanding inference is only half the story.

We also need to understand how the model learns its parameters.

## 10.1 Initial training

Neural network parameters are initialized, usually with random values drawn from suitable distributions.

This includes:

- Token embedding matrix.
- Attention projection matrices.
- Feed-forward network weights.
- Other trainable parameters.

At this stage, the model has not learned useful semantic representations.

## 10.2 Training objectives

The model is trained using objectives that encourage useful representations.

MiniLM is based on Transformer knowledge distillation.

It learns from a larger teacher model, transferring information about the teacher's attention behavior and relationships.

The `all-MiniLM-L6-v2` checkpoint is additionally fine-tuned for sentence-level semantic similarity using sentence pairs and a contrastive-style training objective.

The general idea is to encourage semantically related sentences to have similar representations.

For example:

```text
Sentence A:
"Calculate the sum of two numbers."

Sentence B:
"Add two integers together."
```

These should have relatively close embeddings.

Whereas:

```text
Sentence A:
"Calculate the sum of two numbers."

Sentence C:
"Connect to the database."
```

These should generally be farther apart.

## 10.3 Loss and optimization

A loss function measures how well the model performs its training objective.

Backpropagation calculates how each trainable parameter contributed to the loss.

An optimizer then updates the parameters.

\[
\theta_{\text{new}}=
\theta_{\text{old}}-\eta\nabla_\theta L
\]

This process is repeated over many training examples.

Over time, the model learns parameters that produce useful representations.

## 10.4 Training versus inference

These are two different processes.

| Training | Inference |
|---|---|
| Learns model parameters | Uses learned parameters |
| Calculates loss | Usually does not calculate training loss |
| Uses backpropagation | No backpropagation required |
| Updates weights | Weights remain fixed |
| Requires training data and optimization | Requires input text |

In our project, we use the pretrained model during inference.

We do not retrain MiniLM every time a user asks a question or indexes a new file.

---

# 11. Sentence-BERT vs Word2Vec

It is useful to compare this pipeline with traditional word embedding algorithms.

## 11.1 Word2Vec — Skip-Gram

Skip-Gram uses a target word to predict its surrounding context words.

Example:

```text
Sentence:
The cat sits on the mat.

Target word:
sits

Context:
cat, on, the
```

The objective is approximately:

\[
\max
\sum_t
\sum_{\substack{-c\leq j\leq c\\j\neq0}}
\log P(w_{t+j}\mid w_t)
\]

The algorithm learns word vectors that help predict surrounding words.

## 11.2 Word2Vec — CBOW

CBOW does the reverse.

It uses surrounding words to predict the center word.

\[
\max\sum_t\log P(w_t\mid context(w_t))
\]

Both methods learn embeddings through prediction tasks.

## 11.3 Comparison

| Property | Word2Vec | Sentence-BERT |
|---|---|---|
| Architecture | Shallow neural network | Transformer encoder |
| Input | Usually words | Subword tokens |
| Context | Local window | Self-attention across the input |
| Representation | Static word vector | Contextual token vectors |
| Sentence vector | Requires aggregation or another method | Explicit pooling |
| Context-dependent word representation | No | Yes |
| Training objective | Predict words in context | Distillation and sentence-level similarity training |

### Important distinction

Word2Vec normally gives a word the same learned vector regardless of where it appears.

For example:

```text
"financial bank"
"river bank"
```

The word `bank` has the same Word2Vec embedding in both cases.

A Transformer can produce different contextualized representations for `bank` depending on the surrounding words.

This is one of the main advantages of contextual embeddings.

---

# 12. Connecting the Pipeline to Inception-of-Context

Now let's connect the theory to our actual project.

Our objective is to index source code and retrieve relevant chunks when a user asks a question.

Imagine our repository contains:

```python
def calculate_average(numbers):
    return sum(numbers) / len(numbers)
```

We want to retrieve this function when a user asks:

```text
Which function calculates the average of a list?
```

## 12.1 Indexing phase

During indexing, our system processes the source code.

```text
Source code
    |
    v
AST-based chunking
    |
    v
Function code chunk
    |
    v
SentenceTransformer.encode()
    |
    v
384-dimensional embedding
    |
    v
ChromaDB
```

The embedding model converts the function into a vector.

ChromaDB stores:

- The embedding vector.
- The original code chunk.
- The file path.
- The symbol name.
- The line range.
- Other metadata.

## 12.2 Retrieval phase

The user asks:

```text
Which function calculates the average of a list?
```

We encode the question using the same embedding model.

```text
User question
    |
    v
SentenceTransformer.encode()
    |
    v
384-dimensional query vector
    |
    v
Vector similarity search
    |
    v
Relevant code chunks
```

The retriever compares the question vector against the stored code vectors.

A cosine similarity calculation is:

\[
sim(q,d)=
\frac{q\cdot d}{\|q\|_2\|d\|_2}
\]

Where:

- \(q\) is the question embedding.
- \(d\) is a stored code-chunk embedding.

The most relevant chunks can then be passed to the LLM as context.

## 12.3 Why use the same embedding model?

The query and code chunks must be represented in a compatible vector space.

Using the same embedding model ensures that both are encoded according to the same learned representation system.

This makes their vector similarity meaningful for retrieval.

---

# 13. Actual Python Implementation

Here is how we can inspect the individual operations using the model used in our project.

Install the dependencies:

```bash
pip install sentence-transformers torch transformers
```

## 13.1 Load the model

```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")
```

## 13.2 Tokenization

```python
text = "Calculate the sum of two numbers."

tokens = model.tokenizer(
    text,
    return_tensors="pt"
)

print(tokens["input_ids"])
print(tokens["attention_mask"])
print(model.tokenizer.convert_ids_to_tokens(
    tokens["input_ids"][0]
))
```

This shows the token IDs, attention mask, and corresponding tokens.

## 13.3 Initial token embeddings

```python
transformer = model[0].auto_model

input_ids = tokens["input_ids"]

initial_embeddings = transformer.embeddings.word_embeddings(
    input_ids
)

print(initial_embeddings.shape)
```

This retrieves the learned token embeddings.

For a batch of one sentence:

```text
[1, sequence_length, 384]
```

The complete BERT embedding layer also incorporates positional information and, where applicable, token-type embeddings.

## 13.4 Transformer output

```python
outputs = transformer(
    input_ids=input_ids,
    attention_mask=tokens["attention_mask"]
)

token_vectors = outputs.last_hidden_state

print(token_vectors.shape)
```

This produces contextualized token representations.

Expected shape:

```text
[1, sequence_length, 384]
```

## 13.5 Mean pooling

```python
import torch

attention_mask = tokens["attention_mask"]

mask = attention_mask.unsqueeze(-1).expand(
    token_vectors.size()
).float()

sum_embeddings = torch.sum(
    token_vectors * mask,
    dim=1
)

sum_mask = torch.clamp(
    mask.sum(dim=1),
    min=1e-9
)

sentence_embedding = sum_embeddings / sum_mask

print(sentence_embedding.shape)
```

Expected shape:

```text
[1, 384]
```

## 13.6 Normalization

```python
normalized_embedding = torch.nn.functional.normalize(
    sentence_embedding,
    p=2,
    dim=1
)

print(normalized_embedding.shape)
print(torch.norm(normalized_embedding, p=2, dim=1))
```

Expected norm:

```text
tensor([1.])
```

## 13.7 Using SentenceTransformer.encode()

We can also perform the complete encoding pipeline with one call:

```python
embedding = model.encode(
    text,
    normalize_embeddings=True
)

print(embedding.shape)
print(embedding)
```

Expected shape:

```text
(384,)
```

The `encode()` method handles tokenization, Transformer inference, pooling, and optional final embedding normalization.

The manual code above is for understanding and inspecting the internal operations.

---

# 14. Important Concepts to Remember

| Concept | What it does |
|---|---|
| Tokenization | Converts raw text into token IDs |
| Embedding lookup | Retrieves learned vectors for token IDs |
| Positional embeddings | Add information about token order |
| Self-attention | Allows tokens to incorporate information from other tokens |
| Multi-head attention | Uses multiple learned attention mechanisms |
| Feed-forward network | Further transforms token representations |
| Transformer layers | Repeatedly refine contextual representations |
| Mean pooling | Combines token vectors into one sentence vector |
| L2 normalization | Scales the final vector to unit length |
| Sentence embedding | The final fixed-dimensional representation |

## The complete mental model

The most important distinction is between the three levels of representation:

**1. Token ID**

A numerical identifier for a token.

```text
calculate -> 15234
```

**2. Initial token embedding**

A learned vector retrieved from the embedding matrix.

```text
15234 -> [0.12, 0.45, -0.21, ...]
```

**3. Contextualized token representation**

A transformed vector that incorporates information from the surrounding sequence.

```text
"calculate" in one sentence
        |
        v
Contextualized representation A

"calculate" in another sentence
        |
        v
Contextualized representation B
```

These contextualized representations are then combined through pooling to produce the final sentence embedding.

\[
\boxed{
\text{Text}
\rightarrow
\text{Token IDs}
\rightarrow
\text{Initial Embeddings}
\rightarrow
\text{Transformer}
\rightarrow
\text{Pooling}
\rightarrow
\text{Normalized Sentence Vector}
}
\]

That final vector is what we store in ChromaDB and use for semantic retrieval in Inception-of-Context.

---

# 15. References

- [Sentence-Transformers Documentation](https://sbert.net/)
- [all-MiniLM-L6-v2 Model Card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)
- [Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks](https://arxiv.org/abs/1908.10084)
- [MiniLM: Deep Self-Attention Distillation for Task-Agnostic Compression of Pre-Trained Transformers](https://arxiv.org/abs/2002.10957)
- [Attention Is All You Need](https://arxiv.org/abs/1706.03762)
- [Word2Vec: Efficient Estimation of Word Representations in Vector Space](https://arxiv.org/abs/1301.3781)

**Final takeaway:** Sentence-BERT does not manually assign semantic features to words. It uses learned token embeddings and Transformer operations to produce contextualized representations, then pools those representations into one vector that captures useful sentence-level semantic information.