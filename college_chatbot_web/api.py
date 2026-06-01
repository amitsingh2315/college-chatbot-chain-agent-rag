from fastapi import FastAPI
from pydantic import BaseModel
from chatbot import college_chatbot_multipdf_chain

app = FastAPI(title="College AI Chatbot API")

class Query(BaseModel):
    query: str

@app.post("/chat")
def chat(q: Query):
    result = college_chatbot_multipdf_chain(q.query)
    return result

@app.get("/")
def home():
    return {"status": "College AI Chatbot API is running"}
