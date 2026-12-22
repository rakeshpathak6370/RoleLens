from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from engine import analyze, roles

app=FastAPI()
@app.get('/')
def home():
    return FileResponse(Path(__file__).with_name('index.html'))

@app.get('/roles')
def presets():
    return roles

class Input(BaseModel):
    cv:str=Field(max_length=40000)
    jd:str=Field(max_length=12000)
    role:str

@app.post('/review')
def review(data:Input):
    try:
        return analyze(data.cv,data.jd,data.role)
    except (KeyError,ValueError) as e:
        raise HTTPException(400,str(e))

@app.post('/extract')
async def extract(file:UploadFile):
    data=await file.read(5_000_001)
    if len(data)>5_000_000: raise HTTPException(400,'Choose a file under 5 MB.')
    buf=BytesIO(data)
    ext=Path(file.filename or '').suffix.lower()
    try:
        if ext=='.pdf':
            from pypdf import PdfReader
            reader=PdfReader(buf)
            if len(reader.pages)>15: raise ValueError()
            text='\n'.join(p.extract_text() or '' for p in reader.pages)
        elif ext=='.docx':
            from docx import Document
            with ZipFile(buf) as z:
                if sum(x.file_size for x in z.infolist())>30000000: raise ValueError()
            doc=Document(buf)
            text='\n'.join([p.text for p in doc.paragraphs]+[c.text for t in doc.tables for r in t.rows for c in r.cells])
        elif ext=='.txt': text=data.decode('utf-8-sig')
        else: raise ValueError()
    except Exception:
        raise HTTPException(400,'Cannot read this file. Try an unlocked PDF (up to 15 pages), DOCX or UTF-8 TXT.')
    if not text.strip(): raise HTTPException(400,'No text found. For a scanned resume, paste the text manually.')
    if len(text)>40000: raise HTTPException(400,'Paste up to 40,000 characters.')
    return {'text':text.strip()}

if __name__=='__main__':
    import uvicorn, threading, webbrowser
    threading.Timer(2,lambda:webbrowser.open('http://127.0.0.1:8765')).start()
    uvicorn.run(app,host='127.0.0.1',port=8765)
