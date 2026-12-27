"""Small Gemini REST adapter with bounded batches and server-side credentials."""
import os
import httpx


def request(model, operation, body):
    model = model.removeprefix("models/")
    response = httpx.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:{operation}",
        headers={"x-goog-api-key": os.environ["GOOGLE_API_KEY"]},
        json=body, timeout=50,
    )
    response.raise_for_status()
    return response.json()


class Embeddings:
    def __init__(self, model):
        self.model = model.removeprefix("models/")

    def embed_documents(self, texts):
        vectors = []
        for start in range(0, len(texts), 50):
            batch = texts[start:start+50]
            result = request(self.model, "batchEmbedContents", {"requests": [
                {"model": "models/" + self.model, "content": {"parts": [{"text": text}]},
                 "outputDimensionality": 768} for text in batch
            ]})
            if len(result["embeddings"]) != len(batch):
                raise RuntimeError("Incomplete embedding response.")
            vectors.extend(item["values"] for item in result["embeddings"])
        return vectors

    def embed_query(self, text):
        return self.embed_documents([text])[0]


class Generator:
    def __init__(self, model):
        self.model = model

    def invoke(self, prompt):
        result = request(self.model, "generateContent", {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        })
        parts = result["candidates"][0]["content"]["parts"]
        return "".join(part.get("text", "") for part in parts if not part.get("thought")).strip()
