from fastapi import FastAPI, UploadFile, File, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pandas as pd
import io
from typing import Optional
from .logic import load_and_process_data, get_available_contracts, analyze_roll

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify the frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global storage for the dataframe (simple in-memory for this demo)
# In a real app, use a database or session-based storage (e.g., Redis)
# or re-upload the file for each request if it's small.
# For this single-user local tool, a global variable is acceptable but fragile if server restarts.
# We will use a simple dictionary keyed by a session_id (or just a single global for simplicity now).
DATA_STORE = {}

class AnalyzeRequest(BaseModel):
    front_contract: str
    back_contract: str
    start_date: str
    end_date: str
    file_id: str

@app.get("/")
def read_root():
    return {"status": "ok", "message": "Roll Analyzer API is running"}

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    try:
        content = await file.read()
        df = load_and_process_data(content)
        
        # Generate a simple ID (filename for now)
        file_id = file.filename
        DATA_STORE[file_id] = df
        
        contracts = get_available_contracts(df)
        min_date = df.index.min().strftime('%Y-%m-%d')
        max_date = df.index.max().strftime('%Y-%m-%d')
        
        return {
            "file_id": file_id,
            "contracts": contracts,
            "min_date": min_date,
            "max_date": max_date,
            "message": "File processed successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/analyze")
def analyze(request: AnalyzeRequest):
    if request.file_id not in DATA_STORE:
        raise HTTPException(status_code=404, detail="File not found. Please upload again.")
    
    df = DATA_STORE[request.file_id]
    
    try:
        result = analyze_roll(
            df, 
            request.front_contract, 
            request.back_contract, 
            request.start_date, 
            request.end_date
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
