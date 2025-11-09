# # import os
# # import pickle
# # import faiss
# # import numpy as np
# # from langchain.schema import Document
# # # from langchain.vectorstores import FAISS

# # from langchain_community.vectorstores import FAISS

# # class FAISSIndexRetrieval:
# #     """
# #     A local retrieval tool using FAISS vectors stored on disk.
# #     """

# #     def __init__(self, name, description, index_path, meta_path, embedder, top_k=5):
# #         self.name = name
# #         self.description = description
# #         self.index_path = index_path
# #         self.meta_path = meta_path
# #         self.embedder = embedder
# #         self.top_k = top_k

# #         if not os.path.exists(index_path) or not os.path.exists(meta_path):
# #             raise FileNotFoundError("FAISS index or metadata file not found.")

# #         print(f"📂 Loading FAISS index from {index_path}")
# #         self.index = faiss.read_index(index_path)
# #         with open(meta_path, "rb") as f:
# #             self.metadata = pickle.load(f)

# #     def run(self, query: str):
# #         """Search the FAISS index for relevant chunks."""
# #         query_vec = np.array([self.embedder(query)], dtype="float32")
# #         distances, indices = self.index.search(query_vec, self.top_k)
# #         results = []

# #         for i, idx in enumerate(indices[0]):
# #             if idx == -1 or idx >= len(self.metadata):
# #                 continue
# #             item = self.metadata[idx]
# #             text = item.get("text", "")
# #             meta = {k: v for k, v in item.items() if k != "text"}
# #             results.append({"text": text, "score": float(distances[0][i]), "metadata": meta})

# #         return {"matches": results}


# import os
# import pickle
# import faiss
# import numpy as np
# from typing import List, Dict, Any


# class FAISSIndexRetrieval:
#     """
#     🔍 Local FAISS-based retrieval tool.
    
#     This tool retrieves semantically similar text chunks from a FAISS index
#     built from your local PDFs. Works with any embedding model that returns
#     float vectors (e.g. SentenceTransformer, OpenAIEmbeddings, etc.)
#     """

#     def __init__(
#         self,
#         name: str,
#         description: str,
#         index_path: str,
#         meta_path: str,
#         embedder,
#         top_k: int = 5,
#     ):
#         self.name = name
#         self.description = description
#         self.index_path = index_path
#         self.meta_path = meta_path
#         self.embedder = embedder
#         self.top_k = top_k

#         # ✅ Load FAISS and metadata
#         if not os.path.exists(index_path) or not os.path.exists(meta_path):
#             raise FileNotFoundError(
#                 f"❌ FAISS index or metadata not found.\nExpected:\n - {index_path}\n - {meta_path}"
#             )

#         print(f"📂 Loading FAISS index from {index_path}")
#         self.index = faiss.read_index(index_path)

#         with open(meta_path, "rb") as f:
#             self.metadata = pickle.load(f)

#         self.dim = self.index.d
#         print(f"✅ FAISS index loaded ({self.dim}-dim, {len(self.metadata)} vectors)")

#     # -------------------------------------------------------------------------
#     def _embed_query(self, query: str) -> np.ndarray:
#         """
#         Compute embedding for query using provided embedder.
#         Compatible with SentenceTransformer or OpenAI-like embedders.
#         """
#         try:
#             # Try SentenceTransformer-style
#             vec = self.embedder.encode([query], convert_to_numpy=True)[0]
#         except AttributeError:
#             try:
#                 # Try OpenAI-style embed_query()
#                 vec = self.embedder.embed_query(query)
#             except Exception:
#                 # Try callable (like a lambda or function)
#                 vec = self.embedder(query)

#         vec = np.array(vec, dtype="float32").reshape(1, -1)

#         if vec.shape[1] != self.dim:
#             raise ValueError(
#                 f"⚠️ Embedding dimension mismatch: got {vec.shape[1]}, expected {self.dim}"
#             )
#         return vec

#     # -------------------------------------------------------------------------
#     def run(self, query: str) -> Dict[str, Any]:
#         """
#         Main retrieval function.
#         Performs vector search and returns top_k matching chunks + metadata.
#         """
#         if not query.strip():
#             raise ValueError("Query cannot be empty.")

#         query_vec = self._embed_query(query)
#         distances, indices = self.index.search(query_vec, self.top_k)

#         results = []
#         for rank, idx in enumerate(indices[0]):
#             if idx == -1 or idx >= len(self.metadata):
#                 continue
#             item = self.metadata[idx]
#             text = item.get("text", "")
#             meta = {k: v for k, v in item.items() if k != "text"}

#             results.append(
#                 {
#                     "rank": rank + 1,
#                     "score": float(distances[0][rank]),
#                     "text": text,
#                     "metadata": meta,
#                 }
#             )

#         print(f"🔍 Retrieved {len(results)} result(s) for query: '{query}'")
#         return {"query": query, "matches": results}


# # -------------------------------------------------------------------------
# # ✅ Test Script (Standalone)
# # -------------------------------------------------------------------------
# if __name__ == "__main__":
#     from sentence_transformers import SentenceTransformer

#     embedder = SentenceTransformer("all-MiniLM-L6-v2")

#     retriever = FAISSIndexRetrieval(
#         name="faiss_retriever",
#         description="Local FAISS retriever for PDF chunks.",
#         index_path="./data/faiss_index.index",
#         meta_path="./data/faiss_index_meta.pkl",
#         embedder=embedder,
#         top_k=3,
#     )

#     query = "Tell me about the Taj Mahal"
#     result = retriever.run(query)

#     print("\n🧠 Top Results:")
#     for match in result["matches"]:
#         print(f"\n🏷️ Namespace: {match['metadata'].get('namespace', 'unknown')}")
#         print(f"📉 Score: {match['score']:.4f}")
#         print(f"📄 {match['text'][:300]}...")

import os
import pickle
import faiss
import numpy as np
from typing import Dict, Any
from google.adk.tools import BaseTool  # ✅ Import ADK's base class


class FAISSIndexRetrieval(BaseTool):
    """
    🔍 Local FAISS-based retrieval tool.
    Fully compatible with ADK LlmAgent.
    """

    def __init__(
        self,
        name: str,
        description: str,
        index_path: str,
        meta_path: str,
        embedder,
        top_k: int = 5,
    ):
        super().__init__(name=name, description=description)  # ✅ ADK requirement
        self.index_path = index_path
        self.meta_path = meta_path
        self.embedder = embedder
        self.top_k = top_k

        # ✅ Load FAISS index + metadata
        if not os.path.exists(index_path) or not os.path.exists(meta_path):
            raise FileNotFoundError(
                f"❌ FAISS index or metadata not found.\nExpected:\n - {index_path}\n - {meta_path}"
            )

        print(f"📂 Loading FAISS index from {index_path}")
        self.index = faiss.read_index(index_path)

        with open(meta_path, "rb") as f:
            self.metadata = pickle.load(f)

        self.dim = self.index.d
        print(f"✅ FAISS index loaded ({self.dim}-dim, {len(self.metadata)} vectors)")

    # -------------------------------------------------------------------------
    def _embed_query(self, query: str) -> np.ndarray:
        """Handles both SentenceTransformer or callable embedders."""
        try:
            vec = self.embedder.encode([query], convert_to_numpy=True)[0]
        except AttributeError:
            try:
                vec = self.embedder.embed_query(query)
            except Exception:
                vec = self.embedder(query)

        vec = np.array(vec, dtype="float32").reshape(1, -1)
        if vec.shape[1] != self.dim:
            raise ValueError(
                f"⚠️ Embedding dimension mismatch: got {vec.shape[1]}, expected {self.dim}"
            )
        return vec

    # -------------------------------------------------------------------------
    def run(self, input: Dict[str, Any]) -> Dict[str, Any]:
        """
        ADK-compatible method.
        Called when LlmAgent invokes this tool.
        Expects input like: {"query": "What is the Taj Mahal?"}
        """
        query = input.get("query") or input.get("text")
        if not query:
            raise ValueError("Missing 'query' in input payload.")

        query_vec = self._embed_query(query)
        distances, indices = self.index.search(query_vec, self.top_k)

        results = []
        for rank, idx in enumerate(indices[0]):
            if idx == -1 or idx >= len(self.metadata):
                continue
            item = self.metadata[idx]
            text = item.get("text", "")
            meta = {k: v for k, v in item.items() if k != "text"}

            results.append(
                {
                    "rank": rank + 1,
                    "score": float(distances[0][rank]),
                    "text": text,
                    "metadata": meta,
                }
            )

        print(f"🔍 Retrieved {len(results)} result(s) for query: '{query}'")
        return {"query": query, "matches": results}
