# 🎓 College AI Chatbot — Agentic RAG System

An intelligent multi-agent chatbot that answers college-related queries using **WhatsApp chat data**, **student CSV database**, and **multiple PDF documents** — powered by **Groq LLM** and **LangChain**.

> **Live Demo:** [Deploy on Render](#-render-deployment-guide) | **Single Streamlit service — no backend required**

---

## 📁 Project Structure

```
college_chatbot/              ← GitHub repo root
├── .gitignore
├── README.md
├── akgec_data.csv            # Student database (Roll No, Marks, etc.)
├── chat_data.txt             # WhatsApp group chat export
├── pdf_file/                 # 11 college PDFs for knowledge base
│   ├── AdmissionBrochure2024-25.pdf
│   ├── AKG-Placement-Brochure-2024_25.pdf
│   ├── akgec liberary user manual.pdf
│   ├── AKGEC-Mandatory-Disclosure-_2025-26.pdf
│   ├── akgec_webdata.pdf
│   ├── CSR-Brochure.pdf
│   ├── ECO-friendly-brochure.pdf
│   ├── EMERGENCE-22-24.pdf
│   ├── Information-Booklet-2025-26.pdf
│   ├── NIRF-ENGINEERING-2025.pdf
│   └── NIRF-INNOVATION-2025.pdf
└── college_chatbot_web/      ← Render Root Directory
    ├── app.py                # Streamlit UI (main entry point)
    ├── chatbot.py            # Core multi-agent logic
    ├── api.py                # FastAPI (local use only)
    └── requirements.txt
```

> **Note:** `chat_db_chain/` and `pdf_db_multipdf_chain/` (ChromaDB vector stores) are git-ignored. They are built automatically on first startup.

---

## 🤖 Architecture

```
User Query (Streamlit UI)
    │
    ├─→ WhatsApp Agent  (chat_data.txt  → ChromaDB → Groq LLM)
    │       └─ Answer found? → STOP ✅
    │
    ├─→ Student Agent   (akgec_data.csv → Pandas  → Groq LLM)
    │       └─ Answer found? → STOP ✅
    │
    └─→ PDF Agent       (pdf_file/*.pdf → ChromaDB → Groq LLM)
            └─ Answer found? → STOP ✅
                  └─ No data → "Data available nahi hai."
```

**Single-service deployment** — Streamlit calls chatbot logic directly (no FastAPI/HTTP needed on Render).

---

## 🧠 Agents

| Agent | Data Source | Technology | Purpose |
|-------|-------------|------------|---------|
| **WhatsApp Agent** | `chat_data.txt` | ChromaDB + Groq | Chat analysis: who talked most, etc. |
| **Student Agent** | `akgec_data.csv` | Pandas + Groq | Student info: marks, phone, email, branch |
| **PDF Agent** | `pdf_file/*.pdf` | ChromaDB + Groq | College info: fees, timings, placement, faculty |

---

## 🛠️ Tech Stack

| Component | Tool |
|-----------|------|
| **UI** | Streamlit |
| **LLM** | Groq API — `llama-3.3-70b-versatile` |
| **Embeddings** | HuggingFace — `sentence-transformers/all-MiniLM-L6-v2` |
| **Vector DB** | ChromaDB (persistent) |
| **PDF Loader** | LangChain PyPDFLoader |
| **CSV Engine** | Pandas |
| **Framework** | LangChain |

---

## 💬 Example Queries

| Query | Agent | Answer |
|-------|-------|--------|
| `library timing` | PDF Agent | Library ka timing 8:30 AM – 9 PM hai |
| `Shobhit ka number` | Student Agent | Shobhit ka contact no hai: 9369807523 |
| `who abused most` | WhatsApp Agent | Aditya ne sabse zyada gaali di |
| `hostel fees` | PDF Agent | Boys hostel Double Seater Rs. 1,40,000 |
| `who is S.L. Kapoor` | PDF Agent | AKGEC ke founder chairman hain |
| `placement 2024 highest package` | PDF Agent | 44 LPA raha hai |

---

## ⚡ Local Development

### 1. Clone & Setup

```bash
git clone https://github.com/YOUR_USERNAME/college_chatbot.git
cd college_chatbot
```

### 2. Create Virtual Environment

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux/Mac
```

### 3. Install Dependencies

```bash
cd college_chatbot_web
pip install -r requirements.txt
```

### 4. Create `.env` file

```bash
# college_chatbot_web/.env
GROQ_API_KEY=gsk_your_groq_key_here
HUGGINGFACEHUB_API_TOKEN=hf_your_token_here
```

### 5. Run the App

```bash
streamlit run app.py
```

Open **http://localhost:8501** in your browser.

> **First run:** ChromaDB will be built from scratch (~3–5 min). Subsequent runs load from cache instantly.

---

## 🚀 Render Deployment Guide

### Architecture on Render

**One Web Service** — Streamlit serves the complete app. No separate backend needed.

### Step 1: Push to GitHub

```bash
git add .
git commit -m "Render deployment ready"
git push origin main
```

> ⚠️ Make your GitHub repository **private** (it contains student data).

### Step 2: Create Render Web Service

1. Go to [render.com](https://render.com) → **New +** → **Web Service**
2. Connect your GitHub repository
3. Configure the service:

| Setting | Value |
|---------|-------|
| **Name** | `college-ai-chatbot` |
| **Root Directory** | `college_chatbot_web` |
| **Runtime** | `Python 3` |
| **Build Command** | `pip install -r requirements.txt` |
| **Start Command** | `streamlit run app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true` |
| **Instance Type** | `Free` |

### Step 3: Set Environment Variables

In Render Dashboard → **Environment** tab, add:

| Key | Value |
|-----|-------|
| `GROQ_API_KEY` | `gsk_your_groq_key_here` |
| `HUGGINGFACEHUB_API_TOKEN` | `hf_your_token_here` |
| `TOKENIZERS_PARALLELISM` | `false` |
| `HF_HOME` | `/opt/render/project/src/college_chatbot_web/.hf_cache` |

### Step 4: Deploy

Click **Create Web Service** → Render will build and deploy automatically.

### Step 5: Wait for Cold Start

First deployment takes **~5–8 minutes** because:
1. Installing Python packages (~2 min)
2. Downloading HuggingFace embedding model (~1 min)
3. Building ChromaDB from WhatsApp chat (~2 min)
4. Building ChromaDB from 11 PDFs (~2 min)

After first deploy, **subsequent cold starts take ~3–4 min** (packages are cached, only ChromaDB rebuilds).

Your app will be live at: `https://college-ai-chatbot.onrender.com`

---

## ⚠️ Render Free Tier Limitations

| Limitation | Impact | Solution |
|------------|--------|----------|
| **Ephemeral filesystem** | ChromaDB rebuilt on each restart | ~4 min cold start. Acceptable for free tier. |
| **Spins down after 15 min idle** | First request after idle is slow | Use [UptimeRobot](https://uptimerobot.com) to ping every 14 min (free) |
| **512 MB RAM** | Tight but sufficient (~395 MB estimated) | `TOKENIZERS_PARALLELISM=false` helps |
| **No persistent disk** | Can't cache ChromaDB across restarts | Upgrade to Render Starter ($7/mo) for persistent disk |

---

## 🔑 Required API Keys

| Key | Where to get |
|-----|-------------|
| `GROQ_API_KEY` | [console.groq.com/keys](https://console.groq.com/keys) — Free tier |
| `HUGGINGFACEHUB_API_TOKEN` | [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens) — Free |

---

## ✅ Deployment Verification Checklist

- [ ] Render build completes without errors
- [ ] Logs show `chatbot ready!`
- [ ] UI loads at your Render URL
- [ ] `library timing` query returns PDF response
- [ ] `shobhit ka number` returns student data
- [ ] WhatsApp-style query returns chat response
- [ ] `.env` is NOT visible in GitHub repo

---

## 📌 Key Features

- ✅ **Agentic AI System** — auto routes to correct data source
- ✅ **Hinglish Answers** — responds in Hindi + English mix
- ✅ **Multi-PDF Support** — loads all PDFs from folder automatically
- ✅ **Persistent ChromaDB** — cached vector stores, no re-indexing on warm restarts
- ✅ **Hybrid Search** — triple-layer keyword + vector search
- ✅ **Groq LLM** — fast inference with llama-3.3-70b-versatile
- ✅ **Single Service Deployment** — one Streamlit app, no backend required

---

## 👤 Author

**Amit Kumar** — B.Tech, AKGEC
