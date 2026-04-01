import numpy as np

vector_store = []


async def add_vector(text, embedding):

    vector_store.append((text, embedding))


async def search_vectors(query):

    # placeholder simple search
    results = []

    for text, emb in vector_store:
        results.append(text)

    return results[:3]