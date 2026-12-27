import os
import base64
import secrets
from cryptography.fernet import Fernet, InvalidToken
import json
import re
import time
import uuid
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from gemini import Embeddings, Generator

from prompts import QA_SYSTEM_PROMPT, QA_USER_PROMPT, TOPIC_EXTRACTION_PROMPT

load_dotenv(Path(__file__).parent / ".env")

CHUNK_SIZE = 400
CHUNK_OVERLAP = 40
MAX_PDF_PAGES = 50
MAX_PDF_CHARS = 120_000
EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-2")
LLM_MODEL = os.getenv("GEMINI_LLM_MODEL", "gemini-3.5-flash-lite")


class RAGPipeline:
    def __init__(self):
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key or api_key == "your_gemini_api_key_here":
            raise ValueError(
                "GOOGLE_API_KEY is missing. Copy .env.example to .env and add your Gemini API key."
            )

        self.embeddings = Embeddings(EMBEDDING_MODEL)
        self.llm = Generator(LLM_MODEL)
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        key = os.getenv("DOCUMENT_SESSION_KEY")
        if os.getenv("VERCEL") and not key:
            raise ValueError("Missing document session key.")
        self.cipher = Fernet(base64.urlsafe_b64encode(bytes.fromhex(key)[:32]) if key else Fernet.generate_key())

    def extract_text_from_pdf(self, file_path: str) -> tuple[str, list[str], int]:
        reader = PdfReader(file_path)
        page_count = len(reader.pages)

        if page_count > MAX_PDF_PAGES:
            raise ValueError(
                f"PDF has {page_count} pages. This app supports PDFs up to {MAX_PDF_PAGES} pages."
            )

        pages = []
        for page in reader.pages:
            text = page.extract_text()
            pages.append(text.strip() if text else "")

        full_text = "\n\n".join(pages).strip()
        if not full_text:
            raise ValueError("Could not extract text from PDF. The file may be scanned or image-based.")

        if len(full_text) > MAX_PDF_CHARS:
            raise ValueError(
                f"PDF text is too long ({len(full_text):,} characters). "
                f"Maximum supported is {MAX_PDF_CHARS:,} characters."
            )

        return full_text, pages, page_count

    def chunk_text(self, text: str) -> list[str]:
        return self.text_splitter.split_text(text)

    def store_vectors(self, chunks, vectors, session_id):
        matrix = np.asarray(vectors, dtype=np.float32)
        if matrix.ndim != 2 or len(chunks) != len(matrix) or not chunks:
            raise ValueError("Invalid document embeddings")
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        return [chunks, matrix / np.maximum(norms, 1e-12)]

    def embed_and_store(self, chunks, session_id):
        return self.store_vectors(chunks, self.embeddings.embed_documents(chunks), session_id)

    def embed_query(self, query):
        return self.embeddings.embed_query(query)

    @staticmethod
    def cosine_similarity(vec_a, vec_b):
        return float(np.dot(vec_a, vec_b) / max(np.linalg.norm(vec_a) * np.linalg.norm(vec_b), 1e-12))

    def retrieve(self, collection, query, top_k=4):
        chunks, matrix = collection
        vector = np.asarray(self.embed_query(query), dtype=np.float32)
        scores = matrix @ (vector / max(np.linalg.norm(vector), 1e-12))
        return [{"text": chunks[idx], "index": int(idx), "score": float(scores[idx])}
                for idx in np.argsort(-scores)[:top_k]]

    def _invoke_llm_with_retry(self, prompt: str, max_retries: int = 3) -> str:
        last_error = None
        for attempt in range(max_retries):
            try:
                response = self.llm.invoke(prompt)
                return response.content if hasattr(response, "content") else str(response)
            except Exception as exc:
                last_error = exc
                error_text = str(exc)
                if "429" not in error_text and "quota" not in error_text.lower():
                    raise
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                raise ValueError(
                    "Gemini API quota exceeded. Wait 1–2 minutes and try again."
                ) from exc
        raise last_error

    def _parse_json_response(self, content: str) -> dict:
        content = content.strip()
        if content.startswith("```"):
            content = re.sub(r"^```(?:json)?\n?", "", content)
            content = re.sub(r"\n?```$", "", content)

        try:
            return json.loads(content)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", content, re.DOTALL)
            if match:
                return json.loads(match.group())
            return {"topics": []}

    def extract_topics(self, text: str) -> list[dict]:
        excerpt = text[:3000]
        prompt = TOPIC_EXTRACTION_PROMPT.format(excerpt=excerpt)
        content = self._invoke_llm_with_retry(prompt)
        result = self._parse_json_response(content)
        topics = result.get("topics", [])
        return [
            {"name": t.get("name", "Topic"), "weight": min(100, max(1, int(t.get("weight", 50))))}
            for t in topics[:6]
        ]

    def build_page_stats(self, pages: list[str]) -> list[dict]:
        return [
            {
                "page": idx + 1,
                "words": len(page.split()) if page else 0,
                "chars": len(page),
            }
            for idx, page in enumerate(pages)
        ]

    def process_pdf(self, file_path: str, file_name: str) -> dict:
        session_id = uuid.uuid4().hex
        full_text, pages, page_count = self.extract_text_from_pdf(file_path)
        chunks = self.chunk_text(full_text)
        # Keep the private index with the browser, so any worker can answer a follow-up.
        if len(chunks) > 450:
            raise ValueError("Document contains too many sections.")
        vectors = np.asarray(self.embeddings.embed_documents(chunks), dtype="<f4")
        if vectors.shape != (len(chunks), 768):
            raise ValueError("Unexpected embedding dimensions.")
        state = {"file_name": file_name, "chunks": chunks,
                 "vectors": base64.b64encode(vectors.tobytes()).decode()}
        session_id = self.cipher.encrypt(json.dumps(state, ensure_ascii=False).encode()).decode()
        topics = self.extract_topics(full_text)
        page_stats = self.build_page_stats(pages)
        word_count = len(full_text.split())

        return {
            "session_id": session_id,
            "file_name": file_name,
            "page_count": page_count,
            "word_count": word_count,
            "char_count": len(full_text),
            "chunk_count": len(chunks),
            "preview": full_text[:280] + ("..." if len(full_text) > 280 else ""),
            "topics": topics,
            "page_stats": page_stats,
        }

    def answer_question(self, session_id: str, question: str) -> dict:
        try:
            session = json.loads(self.cipher.decrypt(session_id.encode(), ttl=3600))
        except InvalidToken as exc:
            raise ValueError("Session expired. Upload the PDF again.") from exc
        vectors = np.frombuffer(base64.b64decode(session["vectors"]), dtype="<f4").reshape(-1, 768)
        question = question.strip()
        if not question:
            raise ValueError("Please enter a question.")

        collection = self.store_vectors(session["chunks"], vectors.tolist(), uuid.uuid4().hex)
        try:
            hits = self.retrieve(collection, question, top_k=4)
        finally:
            collection.clear()
        if not hits:
            return {
                "answer": "I could not find relevant information in the uploaded PDF.",
                "sources": [],
            }

        context = "\n\n---\n\n".join(
            f"[Chunk {h['index'] + 1}, relevance {h['score']:.2f}]\n{h['text']}"
            for h in hits
        )

        prompt = (
            QA_SYSTEM_PROMPT
            + "\n\n"
            + QA_USER_PROMPT.format(
                document_title=session["file_name"],
                retrieved_context=context,
                question=question,
            )
        )

        answer = self._invoke_llm_with_retry(prompt).strip()
        sources = [
            {
                "chunk": h["index"] + 1,
                "score": h["score"],
                "excerpt": h["text"][:160] + ("..." if len(h["text"]) > 160 else ""),
            }
            for h in hits
        ]

        return {"answer": answer, "sources": sources}
