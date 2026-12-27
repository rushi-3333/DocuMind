# 📄 DocuMind

**[Interactive sample](https://rushi-3333.github.io/Rushi-Protfolio/demos/documents/)** · Search sample pages and see the passage that matched. The preview runs locally in your browser. The full PDF question-answering service requires FastAPI, Qdrant and a server-side Google API key.

### AI-Powered PDF Question Answering System using RAG

DocuMind is a Retrieval-Augmented Generation (RAG) application that allows users to upload PDF documents and interact with them through natural language queries. The system retrieves relevant document sections using semantic search and generates accurate answers grounded entirely in the uploaded PDF.

---

## 🚀 Features

* 📤 Upload PDF documents
* 💬 Ask questions in natural language
* 🔍 Semantic search using vector embeddings
* 🧠 Gemini-powered answer generation
* 📊 Document analytics dashboard
* 📄 Topic extraction and page statistics
* ⚡ FastAPI backend with React frontend
* 🎯 Hallucination-reduced responses using RAG

---

## 🏗️ Architecture

```text
PDF Upload
    │
    ▼
PyPDF Text Extraction
    │
    ▼
LangChain Chunking
    │
    ▼
Gemini Embeddings
    │
    ▼
Qdrant Vector Store
    │
    ▼
Semantic Retrieval
    │
    ▼
Gemini LLM
    │
    ▼
Document-Grounded Answer
```

---

## 🛠️ Tech Stack

### Frontend

* React
* Vite
* CSS

### Backend

* FastAPI
* Python

### AI & RAG

* Gemini 2.5 Flash Lite
* Gemini Embeddings
* LangChain
* Qdrant Vector Database

### Document Processing

* PyPDF
* NumPy

---

## 📂 Project Structure

```text
DocuMind/
│
├── backend/
│   ├── app.py
│   ├── pdf_engine.py
│   ├── rag_pipeline.py
│   ├── prompts.py
│   ├── uploads/
│   └── vectorstore/
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── App.jsx
│   │   └── App.css
│   │
│   ├── package.json
│   └── index.html
│
└── README.md
```

---

## ⚙️ Installation

### Clone Repository

```bash
git clone https://github.com/your-username/DocuMind.git
cd DocuMind
```

### Backend Setup

```bash
cd backend

python -m venv venv

# Windows
venv\Scripts\activate

pip install -r requirements.txt
```

Create a `.env` file:

```env
GOOGLE_API_KEY=YOUR_GEMINI_API_KEY
```

Run Backend:

```bash
python app.py
```

Backend URL:

```text
http://localhost:8000
```

API Documentation:

```text
http://localhost:8000/docs
```

### Frontend Setup

```bash
cd frontend

npm install

npm run dev
```

Frontend URL:

```text
http://localhost:5173
```

---

## 📊 Workflow

1. Upload a PDF document
2. Extract text using PyPDF
3. Split content into chunks with LangChain
4. Generate embeddings using Gemini
5. Store vectors in Qdrant
6. Retrieve relevant chunks using semantic similarity
7. Generate answers using Gemini LLM
8. Display source-supported responses

---

## 📡 API Endpoints

### Upload PDF

```http
POST /api/upload
```

### Ask Questions

```http
POST /api/ask
```

---

## 🎯 Use Cases

* Research Paper Analysis
* Technical Documentation Q&A
* Academic Notes Exploration
* Business Reports Review
* Knowledge Base Search
* Policy & Compliance Documents

---

## 📈 Future Enhancements

* Multi-PDF Chat
* PDF Summarization
* OCR Support for Scanned PDFs
* Conversation Memory
* Citation Highlighting
* Cloud Deployment

---

## 🧠 Skills Demonstrated

* Retrieval-Augmented Generation (RAG)
* Vector Databases
* Semantic Search
* Prompt Engineering
* FastAPI Development
* React Development
* LangChain
* Generative AI Applications
* Large Language Models (LLMs)

---

## 📜 License

MIT License

---

⭐ If you found this project useful, please consider giving it a star.


### Running the UI and API on different hosts

Set `VITE_API_URL` on the frontend to the HTTPS API origin before building. Set `FRONTEND_ORIGINS` on the API to the comma-separated list of frontend origins. Keep `GOOGLE_API_KEY` on the server. Use `GET /health` for process health. PDF uploads are limited to 4 MB.


## Combined Vercel deployment

Deploy from the repository root. Install with `npm --prefix frontend ci`, build with `npm --prefix frontend run build`, and serve `frontend/dist`. The server entry point is `api/index.py`. Leave VITE_API_URL unset for same-origin requests. Set GOOGLE_API_KEY privately and redeploy. GET /api/health reports configuration, without contacting the model. Uploaded files are removed after processing. Qdrant holds temporary vectors in memory only.

For Vercel, set DOCUMENT_SESSION_KEY to a private random 32-byte or longer hex value. The browser keeps an encrypted, one-hour search index in page memory. Reloading drops it. The API rebuilds a temporary Qdrant collection per question and clears it after retrieval.
