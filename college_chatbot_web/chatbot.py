import os, re, json, glob

# ── Render / memory optimisations (must be set before HuggingFace imports) ──
_HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("HF_HOME", os.path.join(_HERE, ".hf_cache"))
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

import pandas as pd
from pathlib import Path
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_huggingface.embeddings import HuggingFaceEmbeddings
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_core.documents import Document

# base path (parent folder where data files are)
# Works locally AND on Render (Root Directory = college_chatbot_web → .. = repo root)
BASE = os.path.normpath(os.path.join(_HERE, ".."))

# load env — only if .env file exists (local dev); on Render env vars are injected
_env_path = Path(_HERE) / ".env"
if _env_path.exists():
    load_dotenv(_env_path)
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# llm and embeddings
llm = ChatGroq(
    temperature=0,
    groq_api_key=GROQ_API_KEY,
    model_name="llama-3.3-70b-versatile"
)
embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

NO_DATA = "Data available nahi hai."


# -------- WHATSAPP AGENT --------

def parse_chat(path):
    msgs = []
    pattern = r"(\d{1,2}/\d{1,2}/\d{2,4}),\s(\d{1,2}:\d{2}\s?[APMapm]{2})\s-\s([^:]+):\s(.*)"
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            m = re.match(pattern, line)
            if m:
                date, time, sender, msg = m.groups()
                if "<Media omitted>" not in msg:
                    msgs.append(f"[{date} {time}] {sender.strip()}: {msg.strip()}")
    return msgs

CHAT_DB_DIR = os.path.join(BASE, "chat_db_chain")

print("loading whatsapp chat...")
raw_msgs = parse_chat(os.path.join(BASE, "chat_data.txt"))

if os.path.exists(CHAT_DB_DIR) and os.listdir(CHAT_DB_DIR):
    print("  loading chat vectorstore from cache...")
    chat_db = Chroma(
        persist_directory=CHAT_DB_DIR,
        embedding_function=embeddings,
        collection_name="chat_chain_collection"
    )
else:
    print("  building chat vectorstore (first time)...")
    chat_docs = [Document(page_content=m) for m in raw_msgs]
    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=150)
    chat_chunks = splitter.split_documents(chat_docs)
    chat_db = Chroma.from_documents(
        chat_chunks, embeddings,
        persist_directory=CHAT_DB_DIR,
        collection_name="chat_chain_collection"
    )

chat_retriever = chat_db.as_retriever(search_kwargs={"k": 5})
chat_chunks_count = chat_db._collection.count()

def whatsapp_agent(q):
    docs = chat_retriever.invoke(q)
    if not docs:
        return NO_DATA
    
    context = "\n".join([d.page_content for d in docs])
    prompt = f"""Tu ek WhatsApp group chat analyzer hai.
Neeche diye gaye chat data se question ka jawab de.
Answer Hindi/Hinglish me do.
Agar chat data me jawab na mile toh exactly bol: "Data available nahi hai."

CHAT DATA:
{context}

Question: {q}
Answer:"""
    return llm.invoke(prompt).content

print(f"whatsapp agent ready - {chat_chunks_count} chunks")


# -------- STUDENT AGENT --------

df = pd.read_csv(os.path.join(BASE, "akgec_data.csv"))
df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_").str.replace(".", "", regex=False)
print(f"student data loaded - {len(df)} students")

student_prompt = """You are an expert data analyst.

You are given:
1. A CSV dataset of students
2. A natural language question

Your task:
- Decide which column to search (lookup_column)
- Decide what value to search (lookup_value)
- Decide which column to return (target_column)

Return ONLY valid JSON. No explanation.

Available columns:
university_roll_no, student_name, branch, contact_no, email_address,
personal_email_id, course, 10th_%, 12th_%, btech_%

Example:
Question: "Shobhit ka phone number"
Return:
{"lookup_column": "student_name", "lookup_value": "Shobhit", "target_column": "contact_no"}

Example:
Question: "2300271540023 ka marks"
Return:
{"lookup_column": "university_roll_no", "lookup_value": "2300271540023", "target_column": "btech_%"}
"""

def parse_question(q):
    resp = llm.invoke(student_prompt + f"\nQuestion: {q}")
    text = resp.content.strip()
    if "```" in text:
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
        text = text.strip()
    return json.loads(text)

def search_csv(parsed):
    col = parsed["lookup_column"]
    val = str(parsed["lookup_value"])
    target = parsed["target_column"]
    
    result = df[df[col].astype(str).str.contains(val, case=False, na=False)]
    if result.empty:
        return NO_DATA
    
    row = result.iloc[0]
    name = row.get("student_name", val)
    return f"{name} ka {target.replace('_', ' ')} hai: {row[target]}"

def student_agent(q):
    try:
        parsed = parse_question(q)
        return search_csv(parsed)
    except:
        return NO_DATA

print("student agent ready")


# -------- MULTI PDF AGENT --------

def clean(text):
    text = text.replace("\x0c", " ").replace("\n", " ")
    return re.sub(r"\s{2,}", " ", text).strip()

pdf_folder = os.path.join(BASE, "pdf_file")
pdf_files = glob.glob(os.path.join(pdf_folder, "*.pdf"))
print(f"found {len(pdf_files)} pdfs")

all_docs = []
for path in pdf_files:
    name = os.path.basename(path)
    try:
        pages = PyPDFLoader(path).load()
        for i, p in enumerate(pages):
            all_docs.append(Document(
                page_content=clean(p.page_content),
                metadata={"page": p.metadata.get("page", i), "source": name}
            ))
        print(f"  loaded {name} - {len(pages)} pages")
    except Exception as e:
        print(f"  error loading {name}: {e}")

print(f"total pages: {len(all_docs)}")

pdf_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
pdf_chunks = pdf_splitter.split_documents(all_docs)

PDF_DB_DIR = os.path.join(BASE, "pdf_db_multipdf_chain")

if os.path.exists(PDF_DB_DIR) and os.listdir(PDF_DB_DIR):
    print("  loading pdf vectorstore from cache...")
    pdf_db = Chroma(
        persist_directory=PDF_DB_DIR,
        embedding_function=embeddings,
        collection_name="multipdf_chain_collection"
    )
else:
    print("  building pdf vectorstore (first time)...")
    pdf_db = Chroma.from_documents(
        pdf_chunks, embeddings,
        persist_directory=PDF_DB_DIR,
        collection_name="multipdf_chain_collection"
    )

pdf_retriever = pdf_db.as_retriever(search_kwargs={"k": 5})

stop_words = {"who", "is", "what", "the", "a", "an", "and", "in", "of",
              "tell", "me", "about", "his", "her", "their", "kaun",
              "hai", "kya", "ka", "ki", "ke", "describe", "how", "does",
              "do", "this", "that"}

def get_tokens(q):
    tokens = re.findall(r"[a-zA-Z0-9\.]+", q.lower())
    important = [t for t in tokens if t not in stop_words and len(t) > 1]
    return important if important else tokens

def clean_query(q):
    q = q.lower()
    for phrase in ["who is", "tell me about", "kaun hai", "kaun h", "what is", "describe"]:
        q = q.replace(phrase, "")
    return q.strip()

def keyword_search(q):
    # exact substring
    cq = clean_query(q)
    for d in all_docs:
        if cq in d.page_content.lower():
            return d.page_content
    
    # all tokens match
    tokens = get_tokens(q)
    best = None
    best_count = 0
    for d in all_docs:
        txt = d.page_content.lower()
        count = sum(1 for t in tokens if t in txt)
        if count == len(tokens) and count > best_count:
            best_count = count
            best = d.page_content
    if best:
        return best
    
    # partial match
    best = None
    best_count = 0
    min_match = max(1, len(tokens) // 2)
    for d in all_docs:
        txt = d.page_content.lower()
        count = sum(1 for t in tokens if t in txt)
        if count >= min_match and count > best_count:
            best_count = count
            best = d.page_content
    return best

def search_pdf(q):
    hit = keyword_search(q)
    if hit:
        return hit
    docs = pdf_retriever.invoke(q)
    if docs:
        return "\n".join([d.page_content for d in docs[:3]])
    return None

def pdf_agent(q):
    context = search_pdf(q)
    if not context:
        return NO_DATA
    
    prompt = f"""Sirf neeche diye gaye data ka use karo.
Koi bhi extra baat mat jodo.
Answer Hindi/Hinglish me do.
Agar data me jawab na mile toh exactly bol: "Data available nahi hai."

DATA:
{context}

Question: {q}
Answer:"""
    return llm.invoke(prompt).content

print(f"pdf agent ready - {len(pdf_chunks)} chunks from {len(pdf_files)} pdfs")


# -------- CHAIN LOGIC --------

def college_chatbot_multipdf_chain(q):
    # try whatsapp first
    ans = whatsapp_agent(q)
    if NO_DATA.lower() not in ans.lower():
        return {"answer": ans, "agent": "WHATSAPP_AGENT"}
    
    # then student csv
    ans = student_agent(q)
    if NO_DATA.lower() not in ans.lower():
        return {"answer": ans, "agent": "STUDENT_AGENT"}
    
    # finally pdf
    ans = pdf_agent(q)
    if NO_DATA.lower() not in ans.lower():
        return {"answer": ans, "agent": "PDF_AGENT"}
    
    return {"answer": NO_DATA, "agent": "NONE"}

print("\nchatbot ready!")
