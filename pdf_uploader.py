# import os
# import re
# import sys
# import uuid
# from concurrent.futures import ThreadPoolExecutor, as_completed
# from typing import List

# from dotenv import load_dotenv
# from langchain.text_splitter import RecursiveCharacterTextSplitter
# from langchain_community.document_loaders import PyPDFLoader
# from langchain_community.embeddings import OpenAIEmbeddings
# from pinecone import Pinecone

# # Load environment variables
# load_dotenv()

# PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
# PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME")
# OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")


# def sanitize_namespace(file_path: str) -> str:
#     base_name = os.path.splitext(os.path.basename(file_path))[0]
#     ascii_namespace = re.sub(r"[^a-zA-Z0-9_-]", "_", base_name)
#     return ascii_namespace


# def load_pdf_chunks(file_path: str) -> List[str]:
#     loader = PyPDFLoader(file_path)
#     docs = loader.load()
#     splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
#     chunks = splitter.split_documents(docs)
#     return chunks


# def embed_and_upsert(chunks: List[str], namespace: str):
#     embeddings = OpenAIEmbeddings(
#         model="text-embedding-3-large", openai_api_key=OPENAI_API_KEY
#     )
#     texts = [doc.page_content for doc in chunks]
#     metadata = [doc.metadata for doc in chunks]

#     def embed_one(i: int):
#         text = texts[i]
#         embedding = embeddings.embed_query(text)
#         return {
#             "id": str(uuid.uuid4()),
#             "values": embedding,
#             "metadata": metadata[i] | {"text": text},
#         }

#     print("🧠 Embedding parallel processing...")
#     vectors = []
#     with ThreadPoolExecutor(max_workers=8) as executor:
#         futures = [executor.submit(embed_one, i) for i in range(len(texts))]
#         for future in as_completed(futures):
#             vectors.append(future.result())

#     print(f"🔌 Connecting to Pinecone...")
#     pc = Pinecone(api_key=PINECONE_API_KEY)
#     index = pc.Index(name=PINECONE_INDEX_NAME)

#     print(f"📤 Upserting {len(vectors)} vector(s)...")
#     index.upsert(vectors=vectors, namespace=namespace)
#     print(f"✅ Upsert complete! namespace = '{namespace}'")


# def main():
#     if len(sys.argv) != 3:
#         print("Usage: python pdf_uploader.py /path/to/your/file.pdf your_namespace")
#         return

#     file_path = sys.argv[1]
#     if not os.path.exists(file_path):
#         print(f"❌ File does not exist: {file_path}")
#         return

#     namespace = sys.argv[2]
#     if not re.match(r"^[a-zA-Z0-9_-]+$", namespace):
#         print("❌ Namespace can only conatin alphabet, numbers, _, and -.")
#         return

#     print(f"📄 Loading pdf: {file_path}")
#     chunks = load_pdf_chunks(file_path)
#     print(f"🔗 Number of chunks: {len(chunks)}")

#     if len(chunks) == 0:
#         print("❌ No chunk is extracted from pdf.")
#         return

#     embed_and_upsert(chunks, namespace)


# if __name__ == "__main__":
#     main()


import os
import re
import sys
import uuid
import pickle
import numpy as np
import faiss
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List

from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer

# ======================================================
# ⚙️ Environment setup
# ======================================================
load_dotenv()

FAISS_INDEX_PATH = os.getenv("FAISS_INDEX_PATH", "./data/faiss_index.index")
FAISS_META_PATH = os.path.splitext(FAISS_INDEX_PATH)[0] + "_meta.pkl"
os.makedirs(os.path.dirname(FAISS_INDEX_PATH), exist_ok=True)

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150

# Load embedding model (local)
EMBED_MODEL = os.getenv("EMBED_MODEL", "all-MiniLM-L6-v2")
embedder = SentenceTransformer(EMBED_MODEL)


# ======================================================
# 🔧 Utility Functions
# ======================================================
def sanitize_namespace(file_path: str) -> str:
    """Creates a clean FAISS namespace based on filename."""
    base_name = os.path.splitext(os.path.basename(file_path))[0]
    return re.sub(r"[^a-zA-Z0-9_-]", "_", base_name)


def load_pdf_chunks(file_path: str) -> List[str]:
    """Loads and splits a PDF into overlapping text chunks."""
    loader = PyPDFLoader(file_path)
    docs = loader.load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
    chunks = splitter.split_documents(docs)
    return chunks


def embed_texts(texts: List[str]) -> np.ndarray:
    """Generate embeddings using SentenceTransformers."""
    print(f"🧠 Generating embeddings for {len(texts)} chunks using {EMBED_MODEL}...")
    embeddings = embedder.encode(texts, convert_to_numpy=True, show_progress_bar=True)
    return np.array(embeddings, dtype="float32")


# ======================================================
# 💾 FAISS Save / Append
# ======================================================
def save_to_faiss(vectors: np.ndarray, metadata: list):
    dim = vectors.shape[1]
    print(f"📦 Creating FAISS index (dim={dim})")
    index = faiss.IndexFlatL2(dim)
    index.add(vectors)
    faiss.write_index(index, FAISS_INDEX_PATH)

    with open(FAISS_META_PATH, "wb") as f:
        pickle.dump(metadata, f)

    print(f"✅ Saved FAISS index: {FAISS_INDEX_PATH}")
    print(f"✅ Saved metadata: {FAISS_META_PATH}")
    print(f"📊 Total vectors: {len(metadata)}")


def append_to_faiss(vectors: np.ndarray, metadata: list):
    print("📥 Appending to existing FAISS index...")
    index = faiss.read_index(FAISS_INDEX_PATH)

    with open(FAISS_META_PATH, "rb") as f:
        existing_metadata = pickle.load(f)

    index.add(vectors)
    existing_metadata.extend(metadata)

    faiss.write_index(index, FAISS_INDEX_PATH)
    with open(FAISS_META_PATH, "wb") as f:
        pickle.dump(existing_metadata, f)

    print(f"✅ Appended {len(metadata)} new vectors. Total now: {len(existing_metadata)}")


# ======================================================
# 🚀 Main Logic
# ======================================================
def process_pdf(file_path: str):
    if not os.path.exists(file_path):
        print(f"❌ File not found: {file_path}")
        return

    namespace = sanitize_namespace(file_path)
    print(f"\n📄 Processing PDF: {file_path}  (namespace: {namespace})")

    chunks = load_pdf_chunks(file_path)
    print(f"🔗 Extracted {len(chunks)} chunks")

    if not chunks:
        print("⚠️ No text extracted from PDF.")
        return

    texts = [doc.page_content for doc in chunks]
    metadata = [doc.metadata | {"text": doc.page_content, "namespace": namespace} for doc in chunks]

    vectors = embed_texts(texts)

    if os.path.exists(FAISS_INDEX_PATH):
        append_to_faiss(vectors, metadata)
    else:
        save_to_faiss(vectors, metadata)

    print(f"🎉 Completed processing {file_path}\n")


def main():
    # Process a single file or all PDFs in folder
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python pdf_uploader.py /path/to/file.pdf")
        print("  python pdf_uploader.py ./documents/")
        return

    target = sys.argv[1]

    if os.path.isdir(target):
        pdfs = [os.path.join(target, f) for f in os.listdir(target) if f.lower().endswith(".pdf")]
        print(f"📚 Found {len(pdfs)} PDFs to process.")
        for pdf in pdfs:
            process_pdf(pdf)
        print("✅ All PDFs processed successfully!")
    else:
        process_pdf(target)


if __name__ == "__main__":
    main()

