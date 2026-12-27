# DocuMind

[Open DocuMind](https://documind-pi-lovat.vercel.app/) · For adults only. Use anonymized inputs. Google may review prompts and responses for training.

Extract topics from a text PDF and ask questions with source excerpts. The React client posts to FastAPI, which extracts text with pypdf and calls Gemini for embeddings and generation. NumPy ranks passages by cosine similarity in memory. For document sessions, generate DOCUMENT_SESSION_KEY with `openssl rand -hex 32` and keep it stable across workers. Encrypted document state expires after an hour. There is no account, database or seed step. Only upload files you have permission to send to Google.

## Run locally

Use Python 3.12 and Node 22. Copy `backend/.env.example` to `backend/.env` and set GOOGLE_API_KEY. For document sessions, generate DOCUMENT_SESSION_KEY with `openssl rand -hex 32` and keep it stable across workers. Encrypted document state expires after an hour.

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cd backend
uvicorn app:app --port 8000
```

In a second terminal run `cd frontend && npm ci && npm run dev`. Check the API base in the client when using separate local ports. Build with `npm --prefix frontend run build`.

## Release checks

Import the repository root into Vercel. Install with `npm --prefix frontend ci`, run the build above and publish `frontend/dist`. The Python function uses root requirements. Save the same server variables in the selected Vercel environment and redeploy. Editing a local file has no effect on an existing deployment.

Inspect `/api/health`, then submit a small non-sensitive PDF to `/api/upload` through the UI. Verify the result against the input. Health only checks configuration.
