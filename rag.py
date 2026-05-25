import os
import json
import pickle
import uuid
import numpy as np
import faiss
from typing import List, Dict, Any
from sentence_transformers import SentenceTransformer
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
VECTOR_STORE_DIR = os.path.join(DATA_DIR, "vector_store")
JSON_PATH = os.path.join(DATA_DIR, "all_content.json")

def load_documents(json_path): 

    with open(JSON_PATH, 'r') as file:
        data = json.load(file)
    return data

def chunk_documents(chunk_size = 1000, chunk_overlap = 250):
  text_splitter = RecursiveCharacterTextSplitter(
      chunk_size=chunk_size,
      chunk_overlap=chunk_overlap,
      length_function=len,
      separators=["\n\n", "\n", " ", ""]
  )
  docs = load_documents(JSON_PATH)

  documents = [
    Document(
        page_content=item["text"], 
        metadata={"title": item["title"], "date": item["date"], "url": item["url"]}
    )
    for item in docs
]
  split_docs = text_splitter.split_documents(documents)
  print(f"Split {len(documents)} documents into {len(split_docs)} chunks")
  
  # Show example of a chunk
  if split_docs:
      print(f"\nExample chunk:")
      print(f"Content: {split_docs[0].page_content[:200]}...")
      print(f"Metadata: {split_docs[0].metadata}")
  
  return split_docs 


def embed_and_store():
  split_docs = chunk_documents()
  texts=[doc.page_content for doc in split_docs]
  model = SentenceTransformer("all-MiniLM-L6-v2")
  embeddings = model.encode(texts, show_progress_bar=True)


  collection_name = "race_reports" 
  persist_directory = VECTOR_STORE_DIR
  os.makedirs(persist_directory, exist_ok=True)
  index_path = os.path.join(persist_directory, collection_name)
  faiss_file = os.path.join(index_path, "index.faiss")
  meta_file = os.path.join(index_path, "metadata.pkl")
  
  index = None
  documents = []
  metadatas = []
  ids = []
  
  if os.path.exists(faiss_file):
    index = faiss.read_index(faiss_file)
    with open(meta_file, "rb") as f:
        saved = pickle.load(f)
        documents = saved["documents"]
        metadatas = saved["metadatas"]
        ids = saved["ids"]
    print(f"Loaded existing index. Documents: {len(documents)}")
  
  """Add documents and their embeddings to the vector store"""
  if len(split_docs) != len(embeddings):
      raise ValueError("Number of documents must match number of embeddings")

  print(f"Adding {len(split_docs)} documents to vector store...")

  embeddings_array = np.array(embeddings).astype("float32")
  
  # Create index on first add
  if index is None:
      dim = embeddings_array.shape[1]
      index = faiss.IndexFlatL2(dim)

  index.add(embeddings_array)

  for i, (doc, embedding) in enumerate(zip(split_docs, embeddings)):
      doc_id = f"doc_{uuid.uuid4().hex[:8]}_{i}"
      ids.append(doc_id)
      documents.append(doc.page_content)
      metadata = dict(doc.metadata)
      metadata['doc_index'] = i
      metadata['content_length'] = len(doc.page_content)
      metadatas.append(metadata)

  # Persist
  # save()
  print(f"Successfully added {len(split_docs)} documents. Total: {len(split_docs)}")
  """Persist index and metadata to disk"""
  index_path = os.path.join(persist_directory, collection_name)
  os.makedirs(index_path, exist_ok=True)
  faiss.write_index(index, os.path.join(index_path, "index.faiss"))
  with open(os.path.join(index_path, "metadata.pkl"), "wb") as f:
      pickle.dump({"documents": documents, "metadatas": metadatas, "ids": ids}, f)


def query_func(query: str, top_k: int = 5, score_threshold: float = 0.0) -> List[Dict[str, Any]]:
    print(f"Retrieving documents for query: '{query}'")
    print(f"Top K: {top_k}, Score threshold: {score_threshold}")
    model = SentenceTransformer("all-MiniLM-L6-v2")
    query_embedding = model.encode(query, show_progress_bar=True)
    query_array = np.array([query_embedding]).astype("float32")
    persist_directory = VECTOR_STORE_DIR
    collection_name = "race_reports"
    index_path = os.path.join(persist_directory, collection_name)
    faiss_file = os.path.join(index_path, "index.faiss")
    meta_file = os.path.join(index_path, "metadata.pkl")
    index = faiss.read_index(faiss_file)
    with open(meta_file, "rb") as f:
        saved = pickle.load(f)
        documents = saved["documents"]
        metadatas = saved["metadatas"]
        ids = saved["ids"]
    try:
        distances, indices = index.search(query_array, top_k)

        retrieved_docs = []
        for i, (dist, idx) in enumerate(zip(distances[0], indices[0])):
            if idx == -1:  # FAISS returns -1 for empty slots
                continue

            # Convert L2 distance to a similarity score (lower distance = more similar)
            similarity_score = 1 / (1 + dist)

            if similarity_score >= score_threshold:
                retrieved_docs.append({
                    'id': ids[idx],
                    'content': documents[idx],
                    'metadata': metadatas[idx],
                    'similarity_score': similarity_score,
                    'distance': float(dist),
                    'rank': i + 1
                })

        print(f"Retrieved {len(retrieved_docs)} documents (after filtering)")
        return retrieved_docs

    except Exception as e:
        print(f"Error during retrieval: {e}")
        return []
    
if __name__ == "__main__":
    embed_and_store()
