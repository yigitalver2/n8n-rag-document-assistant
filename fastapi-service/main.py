from fastapi import FastAPI, UploadFile, File
from pydantic import BaseModel
from typing import List
import fitz  
import io

app = FastAPI()

class ChunkRequest(BaseModel):
    title: str
    content: str

def recursive_chunk(text: str, chunk_size: int = 100, overlap: int = 20) -> List[str]:
    # Önce paragraflara böl
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    
    words = []
    for paragraph in paragraphs:
        words.extend(paragraph.split())
    
    chunks = []
    start = 0
    
    while start < len(words):
        end = start + chunk_size
        chunk_words = words[start:end]
        chunk_text = " ".join(chunk_words)
        chunks.append(chunk_text)
        
        if end >= len(words):
            break
            
        start = end - overlap
    
    return chunks

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/chunk-text")
def chunk_text(request: ChunkRequest):
    text = request.content.strip()
    chunks = recursive_chunk(text)
    
    result = []
    for i, chunk in enumerate(chunks):
        result.append({
            "chunk_index": i,
            "text": chunk
        })
    
    return {
        "title": request.title,
        "chunks": result
    }
    
@app.post("/upload-pdf")
async def upload_pdf(file: UploadFile = File(...)):
    contents = await file.read()
    pdf_document = fitz.open(stream=contents, filetype="pdf")
    
    text = ""
    for page in pdf_document:
        text += page.get_text()
    
    pdf_document.close()
    
    if not text.strip():
        return {"error": "No text found in PDF"}
    
    chunks = recursive_chunk(text)
    
    result = []
    for i, chunk in enumerate(chunks):
        result.append({
            "chunk_index": i,
            "text": chunk
        })
    
    return {
        "title": file.filename,
        "chunks": result
    }