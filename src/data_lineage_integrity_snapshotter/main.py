import sqlite3
from fastapi import FastAPI, Depends
from .core import FingerprintEngine, IntegrityManager
from .models import Snapshot

app = FastAPI(title="DLIS Dashboard")

def get_db():
    conn = sqlite3.connect("lineage.db")
    conn.execute("CREATE TABLE IF NOT EXISTS snapshots (id TEXT PRIMARY KEY, data TEXT)")
    try:
        yield conn
    finally:
        conn.close()

@app.post("/snapshot/{pipeline_name}")
async def create_snapshot(pipeline_name: str, data: dict, db: sqlite3.Connection = Depends(get_db)):
    import pandas as pd
    df = pd.DataFrame(data)
    snapshot = FingerprintEngine.generate_snapshot(pipeline_name, df)
    
    db.execute("INSERT INTO snapshots VALUES (?, ?)", (snapshot.snapshot_id, snapshot.model_dump_json()))
    db.commit()
    return {"status": "success", "id": snapshot.snapshot_id}

@app.get("/dashboard")
async def get_dashboard():
    return {"ui": "Tailwind CSS Dashboard Placeholder"}