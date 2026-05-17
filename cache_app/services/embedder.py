'''
from sentence_transformers import SentenceTransformer
import numpy as np

# Loads once on startup — "all-MiniLM-L6-v2" is small, fast, and free
_model = SentenceTransformer("all-MiniLM-L6-v2")

def embed(text: str) -> list[float]:
    """Convert a text string into a vector (list of floats)."""
    vector = _model.encode(text, normalize_embeddings=True)
    return vector.tolist()

def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """
    Measure how similar two vectors are.
    Returns 1.0 = identical meaning, 0.0 = completely different.
    Because we normalize on encode, this is just a dot product.
    """
    a = np.array(vec_a)
    b = np.array(vec_b)
    return float(np.dot(a, b))

#This code uses sentence tansformers which is not compatible on an Intel Mac (x86_64) and PyTorch only published 2.4+ for Apple Silicon and Linux, not Intel Mac. So we're stuck at torch 2.2.2 on our machine.
#The workaround is to swap out sentence-transformers entirely for a lighter embedding library that doesn't need a modern PyTorch. We'll use fastembed instead as it runs on ONNX runtime, has no PyTorch dependency, and produces the same quality embeddings.
'''

from fastembed import TextEmbedding
import numpy as np

# Same model, served via ONNX instead of PyTorch
_model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")

def embed(text: str) -> list[float]:
    """Convert a text string into a vector (list of floats)."""
    vectors = list(_model.embed([text]))  # returns a generator
    return vectors[0].tolist()

def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """
    Measure how similar two vectors are.
    1.0 = identical meaning, 0.0 = completely different.
    """
    a = np.array(vec_a)
    b = np.array(vec_b)
    # Normalize then dot product
    a = a / np.linalg.norm(a)
    b = b / np.linalg.norm(b)
    return float(np.dot(a, b))