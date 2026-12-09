
import os
import re
import json
import hashlib
import numpy as np

from sentence_transformers import SentenceTransformer


# ==================================================
# 1. PATH CONFIGURATION
# ==================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

POLICY_DIR = os.path.join(BASE_DIR, "policy_docs")

CACHE_FILE = os.path.join(BASE_DIR, "policy_cache.json")


# ==================================================
# 2. LOAD EMBEDDING MODEL
# ==================================================

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

print("Loading embedding model...")

model = SentenceTransformer(MODEL_NAME)

print("Embedding model loaded successfully!")


# ==================================================
# 3. IN-MEMORY KNOWLEDGE BASE
# ==================================================

_policy_data = None


# ==================================================
# 4. TEXT CHUNKING
# ==================================================

def chunk_text(text, chunk_size=100):
    """
    Split text into chunks using sentence boundaries.
    Avoid unnecessary sentence overlap.
    """

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero")

    sentences = re.split(r'(?<=[.!?])\s+', text.strip())

    chunks = []
    current_chunk = []
    current_word_count = 0

    for sentence in sentences:

        words = sentence.split()

        if not words:
            continue

        # Handle a sentence longer than the chunk limit
        if len(words) > chunk_size:

            if current_chunk:
                chunks.append(" ".join(current_chunk))
                current_chunk = []
                current_word_count = 0

            # Split the long sentence into smaller parts
            for start in range(0, len(words), chunk_size):
                chunks.append(
                    " ".join(words[start:start + chunk_size])
                )

            continue

        # Start a new chunk if adding the sentence
        # would exceed the word limit
        if current_word_count + len(words) > chunk_size:

            chunks.append(" ".join(current_chunk))

            current_chunk = []
            current_word_count = 0

        current_chunk.extend(words)
        current_word_count += len(words)

    # Add the remaining sentences
    if current_chunk:
        chunks.append(" ".join(current_chunk))

    return chunks


# ==================================================
# 5. GENERATE EMBEDDINGS
# ==================================================

def generate_embedding(text):
    """
    Convert text into a numerical vector.

    all-MiniLM-L6-v2 produces 384-dimensional vectors.
    Normalization makes cosine similarity easy to calculate.
    """

    embedding = model.encode(
        text,
        normalize_embeddings=True
    )

    return embedding.tolist()


# ==================================================
# 6. LOAD POLICY DOCUMENTS
# ==================================================

def load_policy_documents():
    """
    Read all .txt policy files from policy_docs.
    """

    documents = []

    if not os.path.isdir(POLICY_DIR):
        raise FileNotFoundError(
            f"Policy directory not found: {POLICY_DIR}"
        )

    for filename in sorted(os.listdir(POLICY_DIR)):

        if filename.lower().endswith(".txt"):

            filepath = os.path.join(POLICY_DIR, filename)

            with open(filepath, "r", encoding="utf-8") as file:
                content = file.read()

            if content.strip():
                documents.append({
                    "filename": filename,
                    "content": content
                })

    return documents


# ==================================================
# 7. CREATE POLICY CHUNKS
# ==================================================

def create_policy_chunks():
    """
    Convert policy documents into smaller chunks.
    Preserve filenames and chunk IDs for citations.
    """

    documents = load_policy_documents()

    all_chunks = []

    for document in documents:

        chunks = chunk_text(document["content"])

        for index, chunk in enumerate(chunks):

            all_chunks.append({
                "text": chunk,
                "source": document["filename"],
                "chunk_id": index
            })

    return all_chunks


# ==================================================
# 8. LOAD OR CREATE EMBEDDING CACHE
# ==================================================

def build_embeddings():
    """
    Generate embeddings for policy chunks.

    Existing embeddings are reused from JSON.
    New or changed chunks are embedded only once.
    """

    global _policy_data

    # Reuse knowledge base if already loaded
    # during this Python process
    if _policy_data is not None:
        return _policy_data

    chunks = create_policy_chunks()

    # Load existing cache
    if os.path.exists(CACHE_FILE):

        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as file:
                cache = json.load(file)

        except (json.JSONDecodeError, OSError):
            print("Existing cache could not be read. Creating a new cache.")
            cache = {}

    else:
        cache = {}

    updated_cache = {}

    for chunk in chunks:

        text = chunk["text"]
        source = chunk["source"]

        # Include source filename in the hash
        # so identical text in different files
        # remains associated with the correct source.
        hash_content = f"{source}:{text}"

        chunk_hash = hashlib.sha256(
            hash_content.encode("utf-8")
        ).hexdigest()

        if chunk_hash in cache:

            embedding = cache[chunk_hash]["embedding"]

            print(
                f"Using cached embedding: {source}"
            )

        else:

            print(
                f"Generating embedding: {source}"
            )

            embedding = generate_embedding(text)

        updated_cache[chunk_hash] = {
            "text": text,
            "source": source,
            "chunk_id": chunk["chunk_id"],
            "embedding": embedding
        }

    # Save updated cache
    with open(CACHE_FILE, "w", encoding="utf-8") as file:

        json.dump(
            updated_cache,
            file,
            indent=2
        )

    _policy_data = list(updated_cache.values())

    print(f"\nTotal policy chunks: {len(_policy_data)}")
    print(f"Cache saved at: {CACHE_FILE}")

    return _policy_data


# ==================================================
# 9. COSINE SIMILARITY SEARCH
# ==================================================

def search_policy_docs(query: str, top_k=3, min_score=0.30):
    """
    Search policy documents using cosine similarity.

    Returns the most relevant policy chunks.

    min_score is a project-specific threshold,
    not a universal relevance rule.
    """

    if not query or not query.strip():
        return []

    if top_k <= 0:
        return []

    if not 0 <= min_score <= 1:
        raise ValueError("min_score must be between 0 and 1")

    policy_data = build_embeddings()

    if not policy_data:
        return []

    # Generate embedding for customer query
    query_embedding = np.array(
        generate_embedding(query)
    )

    results = []

    for item in policy_data:

        document_embedding = np.array(
            item["embedding"]
        )

        # Both vectors are normalized.
        # Their dot product gives cosine similarity.
        similarity = float(
            np.dot(query_embedding, document_embedding)
        )

        results.append({
            "text": item["text"],
            "source": item["source"],
            "chunk_id": item["chunk_id"],
            "score": similarity
        })

    # Sort from highest to lowest similarity
    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    # Remove results below the relevance threshold
    relevant_results = [
        item for item in results
        if item["score"] >= min_score
    ]

    return relevant_results[:top_k]


# ==================================================
# 10. TEST THE RETRIEVER
# ==================================================

if __name__ == "__main__":

    print("\nBuilding policy knowledge base...")

    build_embeddings()

    test_queries = [
        "Can I request a refund after delivery?",
        "How long does standard shipping take?",
        "What is the policy for damaged products?",
        "Can customers get free international flights?"
    ]

    for query in test_queries:

        print("\n" + "=" * 60)

        print("Customer question:", query)

        search_results = search_policy_docs(
            query,
            top_k=3
        )

        if not search_results:

            print("\nNo sufficiently relevant policy information found.")
            continue

        print("\nRetrieved policy chunks:")

        for result in search_results:

            print("\n--------------------------------")

            print("Source:", result["source"])

            print("Chunk ID:", result["chunk_id"])

            print("Similarity:", round(result["score"], 4))

            print("Policy text:", result["text"])
