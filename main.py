# import os

# from dotenv import load_dotenv


# from google.adk.agents import LlmAgent
# from selfrag.custom_agent import SelfRagAgent
# from selfrag.prompts import (
#     GENERATE_INSTRUCTION,
#     GRADE_DOCUMENT_INSTRUCTION,
#     QUERY_REWRITER_INSTRUCTION,
#     RETRIEVER_INSTRUCTION,
#     HALLUCINATION_CHECK_INSTRUCTION,
#     RELEVANCE_CHECK_INSTRUCTION,
# )
# from google.adk.models.lite_llm import LiteLlm

# import asyncio
# from google.genai import types
# from dotenv import load_dotenv

# from google.adk.runners import InMemoryRunner
# from selfrag.tools.faiss_retrieval_tool import FAISSIndexRetrieval

# load_dotenv()

# # openai = OpenAI()
# LITELLM_API_KEY = os.getenv("LITELLM_API_KEY")
# LITELLM_API_BASE = os.getenv("LITELLM_API_BASE", "https://openrouter.ai/api/v1")
 
# model_1 = "openrouter/deepseek/deepseek-chat-v3-0324:free"
# model_2 = "openrouter/minimax/minimax-m2:free"

# model = LiteLlm(
#     model=model_2,
#     api_key=LITELLM_API_KEY,
#     # api_base=LITELLM_API_BASE,
#     api_base="https://openrouter.ai/api/v1",
# )

# from sentence_transformers import SentenceTransformer

# # Load a small and fast model (change to a larger one if you want better quality)
# local_embedder = SentenceTransformer("all-MiniLM-L6-v2")

# def get_embedding(text: str) -> list[float]:
#     """Compute local embeddings using SentenceTransformers."""
#     vec = local_embedder.encode(text, convert_to_numpy=True).tolist()
#     return vec

# faiss_tool = FAISSIndexRetrieval(
#     name="faiss_retrieval_tool",
#     description="This tool retrieves data from a local FAISS vector store.",
#     index_path="./data/faiss_index.index",
#     meta_path="./data/faiss_index_meta.pkl",
#     embedder=get_embedding,
#     top_k=5,
# )


# retriever = LlmAgent(
#     name="Retriever",
#     model=model,
#     description="This tool retrieves data from the local FAISS vector store.",
#     instruction=RETRIEVER_INSTRUCTION,
#     tools=[faiss_tool],
#     output_key="retriever_result"
# )

# grade_document = LlmAgent(
#     name="GradeDocument",
#     model=model,
#     description="This tool grades documents based on their relevance to a given query and user input.",
#     instruction=GRADE_DOCUMENT_INSTRUCTION,
#     output_key="grade_document_result"
# )

# query_rewriter = LlmAgent(
#     name="QueryRewriter",
#     model=model,
#     description="This tool rewrites queries to improve their relevance.",
#     instruction=QUERY_REWRITER_INSTRUCTION,
#     output_key="query"
# )

# generate = LlmAgent(
#     name="Generate",
#     model=model,
#     description="This tool generates answers based on the retrieved documents and user input.",
#     instruction=GENERATE_INSTRUCTION,
#     output_key="generate_result"
# )

# hallucination_checker = LlmAgent(
#     name="HallucinationChecker",
#     model=model,
#     description="This tool checks for hallucinations in generated answers.",
#     instruction=HALLUCINATION_CHECK_INSTRUCTION,
#     output_key="hallucination_check_result"
# )

# relevance_check = LlmAgent(
#     name="RelevanceCheck",
#     model=model,
#     description="This tool checks the relevance of generated answers.",
#     instruction=RELEVANCE_CHECK_INSTRUCTION,
#     output_key="relevance_check_result"
# )

# root_agent = SelfRagAgent(
#     name="SelfRAGAgent",
#     description="This agent performs self-retrieval-augmented generation.",
#     retriever=retriever,
#     document_grader=grade_document,
#     query_rewriter=query_rewriter,
#     generator=generate,
#     hallucination_checker=hallucination_checker,
#     relevence_checker=relevance_check,
#     output_key="self_rag_result",
# )


# runner = InMemoryRunner(agent=root_agent, app_name="roadtrip_app")
# APP_NAME = "roadtrip_app"
 
 
# async def initialize_session(user_id: str):
#     try:
#         return await runner.session_service.create_session(
#             app_name=APP_NAME,
#             user_id=user_id
#         )
#     except:
#         # Fallback if session already exists
#         return await runner.session_service.create_session(
#             app_name=APP_NAME,
#             user_id=user_id
#         )
 
# async def safe_stream_runner(runner, user_id, session_id, content):
#     """
#     Wraps ADK streaming so it:
#      streams text tokens
#      absorbs GeneratorExit safely
#      avoids AnyIO cancel-scope mismatch
#     """
#     try:
#         async for event in runner.run_async(
#             user_id=user_id,
#             session_id=session_id,
#             new_message=content
#         ):
#             if event and hasattr(event, "content") and event.content.parts:
#                 for part in event.content.parts:
#                     if hasattr(part, "text") and part.text:
#                         yield part.text

#     except GeneratorExit:
#         #  avoid cancel scope crashes
#         return
#     except Exception as e:
#         print("[stream error]", e)
#         return
    
# # ---------------------------------------------------------
# #  Main agent execution with retry
# # ---------------------------------------------------------

# import anyio

# async def safe_close(gen):
#     try:
#         async with anyio.create_task_group() as tg:
#             async with anyio.CancelScope(shield=True):
#                 tg.start_soon(gen.aclose)
#     except Exception:
#         pass

# async def safe_stream(gen):
#     try:
#         async for event in gen:
#             yield event
#     except Exception as e:
#         print("Stream error:", e)
#     finally:
#         await safe_close(gen)

# async def run_roadtrip_prompt(prompt: str, user_id: str):
#     """
#     Runs the Roadtrip MCP-powered ADK agent.
#     Includes:
#     - Session creation
#     - Streaming
#     - Auto retry on failure
#     - Strict JSON output
#     """
 
#     session = await initialize_session(user_id)
#     print("Session:", session)
 
#     content = types.Content(
#         role="user",
#         parts=[types.Part.from_text(text=prompt)]
#     )
 
#     response_text = ""
#     try:
#         async for event in safe_stream(
#             runner.run_async(
#                 user_id=user_id,
#                 session_id=session.id,
#                 new_message=content
#             )
#         ): 

#             if event.partial and event.content and event.content.parts:
#                 for part in event.content.parts:
#                     if getattr(part, "text", None):
#                         print(part.text, end="", flush=True)
#                         response_text += part.text
#             elif not event.partial and event.content and event.content.parts:
#                 for part in event.content.parts:
#                     if getattr(part, "text", None):
#                         print(part.text, end="", flush=True)
#                         response_text += part.text

#             # if event and hasattr(event, "content") and event.content.parts:
#             #     part = event.content.parts[0]
#             #     if hasattr(part, "text") and part.text:
#             #         response_text += part.text

#     except Exception as e:
#         print("Roadtrip Session error, retrying:", e)
#         raise e
        
#     await RoadTripToolset.close()  
#     return response_text.strip()

# async def main():
#     out = await run_roadtrip_prompt(
#         "Plan a 2-day healing scenic road trip from Bangalore to Coorg. Mood = heartbreak.",
#         user_id="demo_user"
#     )
#     print(out)
 
 
# if __name__ == "__main__":
#     asyncio.run(main())



import os
import asyncio
import anyio
from dotenv import load_dotenv

from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm
from google.adk.runners import InMemoryRunner
from google.genai import types

from selfrag.custom_agent import SelfRagAgent
from selfrag.prompts import (
    GENERATE_INSTRUCTION,
    GRADE_DOCUMENT_INSTRUCTION,
    QUERY_REWRITER_INSTRUCTION,
    RETRIEVER_INSTRUCTION,
    HALLUCINATION_CHECK_INSTRUCTION,
    RELEVANCE_CHECK_INSTRUCTION,
)
from faiss_retrieval_tool import FAISSIndexRetrieval
from sentence_transformers import SentenceTransformer


# ==========================================================
# Load environment
# ==========================================================
load_dotenv()
LITELLM_API_KEY = os.getenv("LITELLM_API_KEY")
LITELLM_API_BASE = os.getenv("LITELLM_API_BASE", "https://openrouter.ai/api/v1")

# ==========================================================
# Initialize LLM model
# ==========================================================
model = LiteLlm(
    model="openrouter/minimax/minimax-m2:free",
    api_key=LITELLM_API_KEY,
    api_base=LITELLM_API_BASE,
)

# ==========================================================
# Initialize FAISS Retriever Tool
# ==========================================================
embedder = SentenceTransformer("all-MiniLM-L6-v2")

# Direct embedder function
def embed_text(text: str):
    return embedder.encode(text, convert_to_numpy=True).tolist()

# Create FAISS Tool
faiss_tool = FAISSIndexRetrieval(
    name="faiss_retrieval_tool",
    description="This tool retrieves chunks from a local FAISS index built from PDFs.",
    index_path="data/faiss_index.index",
    meta_path="data/faiss_index_meta.pkl",
    embedder=embed_text,
    top_k=5,
)

# ==========================================================
# Build RAG Agents
# ==========================================================
retriever = LlmAgent(
    name="Retriever",
    model=model,
    description="Retrieves relevant PDF chunks from FAISS index based on query.",
    instruction=RETRIEVER_INSTRUCTION,
    tools=[faiss_tool],
    output_key="retriever_result",
)

grade_document = LlmAgent(
    name="GradeDocument",
    model=model,
    description="Grades retrieved documents for relevance to query.",
    instruction=GRADE_DOCUMENT_INSTRUCTION,
    output_key="grade_document_result",
)

query_rewriter = LlmAgent(
    name="QueryRewriter",
    model=model,
    description="Rewrites queries to improve search accuracy.",
    instruction=QUERY_REWRITER_INSTRUCTION,
    output_key="query",
)

generate = LlmAgent(
    name="Generate",
    model=model,
    description="Generates coherent answers from retrieved chunks.",
    instruction=GENERATE_INSTRUCTION,
    output_key="generate_result",
)

hallucination_checker = LlmAgent(
    name="HallucinationChecker",
    model=model,
    description="Checks if the generated answer contains hallucinations.",
    instruction=HALLUCINATION_CHECK_INSTRUCTION,
    output_key="hallucination_check_result",
)

relevance_check = LlmAgent(
    name="RelevanceCheck",
    model=model,
    description="Ensures the generated response stays on topic.",
    instruction=RELEVANCE_CHECK_INSTRUCTION,
    output_key="relevance_check_result",
)

# ==========================================================
# Root Self-RAG Agent
# ==========================================================
root_agent = SelfRagAgent(
    name="SelfRAGAgent",
    description="Performs retrieval-augmented generation using local FAISS store.",
    retriever=retriever,
    document_grader=grade_document,
    query_rewriter=query_rewriter,
    generator=generate,
    hallucination_checker=hallucination_checker,
    relevence_checker=relevance_check,
    output_key="self_rag_result",
)
APP_NAME = "doc_retrieval_app"
runner = InMemoryRunner(agent=root_agent, app_name=APP_NAME)



# ==========================================================
# Helper Functions
# ==========================================================
# async def initialize_session(user_id: str):
#     """Create or reuse a session for the user."""
#     return await runner.session_service.create_session(app_name=APP_NAME, user_id=user_id)
async def initialize_session(user_id: str):
    try:
        return runner.session_service.create_session(
            app_name=APP_NAME,
            user_id=user_id
        )
    except:
        # Fallback if session already exists
        return runner.session_service.create_session(
            app_name=APP_NAME,
            user_id=user_id
        )

async def safe_stream(gen):
    """Stream ADK output safely."""
    try:
        async for event in gen:
            yield event
    except Exception as e:
        print("⚠️ Stream error:", e)

async def run_rag_query(prompt: str, user_id: str = "demo_user"):
    """Runs the RAG pipeline end-to-end."""
    session = await initialize_session(user_id)
    print(dir(session))

    # print(f"🧩 Started session: {session.id}")

    content = types.Content(role="user", parts=[types.Part.from_text(text=prompt)])
    response_text = ""

    async for event in safe_stream(
        runner.run_async(user_id=user_id, session_id=session.id, new_message=content)
    ):
        if event.partial and event.content and event.content.parts:
            for part in event.content.parts:
                if getattr(part, "text", None):
                    print(part.text, end="", flush=True)
                    response_text += part.text
        elif not event.partial and event.content and event.content.parts:
            for part in event.content.parts:
                if getattr(part, "text", None):
                    print(part.text, end="", flush=True)
                    response_text += part.text

    return response_text.strip()


# ==========================================================
# Entry Point
# ==========================================================
async def main():
    # query = "Summarize key details about the Taj Mahal."
    query = "How many pds are in the vector store?"
    print(f"🧠 Query: {query}\n{'='*50}")
    result = await run_rag_query(query)
    print("\n\n✅ Final Output:\n", result)


if __name__ == "__main__":
    asyncio.run(main())
