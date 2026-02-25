import io
import json

import pandas as pd
import uvicorn
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware

from trade_matcher import match_trades
from metrics import compute_all

app = FastAPI(title="Trade Analyser API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/analyze")
async def analyze(file: UploadFile = File(...)):
    content = await file.read()
    df = pd.read_csv(io.StringIO(content.decode("utf-8")))

    # Clean column names
    df.columns = df.columns.str.strip().str.lower()

    # Ensure required columns
    required = {"symbol", "trade_type", "quantity", "price", "order_execution_time", "expiry_date"}
    missing = required - set(df.columns)
    if missing:
        return {"error": f"Missing columns: {missing}"}

    # Match trades
    completed, open_positions = match_trades(df)

    # Compute all metrics
    result = compute_all(completed, open_positions)

    return result


@app.get("/api/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
