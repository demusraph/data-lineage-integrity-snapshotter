import asyncio
import json
import sqlite3
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

# --- Core Infrastructure ---

class LineageSnapshot(BaseModel):
    id: str
    timestamp: float
    source_node: str
    target_node: str
    checksum: str
    integrity_status: str
    metadata: Dict[str, Any]

class IntegrityEngine:
    def __init__(self, db_path: str = "lineage.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS snapshots (
                    id TEXT PRIMARY KEY,
                    timestamp REAL,
                    source_node TEXT,
                    target_node TEXT,
                    checksum TEXT,
                    integrity_status TEXT,
                    metadata TEXT
                )
            """)

    def get_all(self) -> List[Dict]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM snapshots ORDER BY timestamp DESC LIMIT 100")
            return [dict(row) for row in cursor.fetchall()]

# --- Web Application ---

app = FastAPI(title="Data Lineage Integrity Snapshotter")
engine = IntegrityEngine()

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en" class="dark">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Integrity Dashboard</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script>
        tailwind.config = { darkMode: 'class', theme: { extend: { colors: { bg: '#09090B', card: '#121214', border: '#27272A' } } } }
    </script>
</head>
<body class="bg-[#09090B] text-zinc-300 font-sans antialiased min-h-screen p-8">
    <div class="max-w-6xl mx-auto">
        <header class="mb-10">
            <h1 class="text-2xl font-semibold text-white tracking-tight">Lineage Integrity Monitor</h1>
            <p class="text-zinc-500 text-sm mt-1">Real-time snapshot verification and audit trail.</p>
        </header>

        <div class="grid grid-cols-1 gap-6">
            <div class="bg-[#121214] border border-[#27272A] rounded-lg p-6">
                <table class="w-full text-left border-collapse">
                    <thead>
                        <tr class="text-xs uppercase tracking-wider text-zinc-500 border-b border-[#27272A]">
                            <th class="pb-4">Timestamp</th>
                            <th class="pb-4">Source</th>
                            <th class="pb-4">Target</th>
                            <th class="pb-4">Status</th>
                            <th class="pb-4 font-mono">Checksum</th>
                        </tr>
                    </thead>
                    <tbody id="snapshot-body" class="text-sm">
                        <!-- Data injected via JS -->
                    </tbody>
                </table>
            </div>
        </div>
    </div>

    <script>
        async function fetchSnapshots() {
            const res = await fetch('/api/snapshots');
            const data = await res.json();
            const tbody = document.getElementById('snapshot-body');
            tbody.innerHTML = data.map(s => `
                <tr class="border-b border-[#27272A] hover:bg-[#18181B] transition-colors">
                    <td class="py-4 font-mono text-zinc-400">${new Date(s.timestamp * 1000).toLocaleString()}</td>
                    <td class="py-4">${s.source_node}</td>
                    <td class="py-4">${s.target_node}</td>
                    <td class="py-4">
                        <span class="px-2 py-1 rounded text-[10px] uppercase font-bold ${s.integrity_status === 'VALID' ? 'bg-emerald-950 text-emerald-400' : 'bg-red-950 text-red-400'}">
                            ${s.integrity_status}
                        </span>
                    </td>
                    <td class="py-4 font-mono text-xs text-zinc-600">${s.checksum.substring(0, 16)}...</td>
                </tr>
            `).join('');
        }
        fetchSnapshots();
        setInterval(fetchSnapshots, 5000);
    </script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
async def get_dashboard():
    return HTML_TEMPLATE

@app.get("/api/snapshots")
async def get_snapshots():
    return engine.get_all()

@app.post("/api/snapshots")
async def create_snapshot(snapshot: LineageSnapshot):
    with sqlite3.connect(engine.db_path) as conn:
        conn.execute(
            "INSERT INTO snapshots VALUES (?, ?, ?, ?, ?, ?, ?)",
            (snapshot.id, snapshot.timestamp, snapshot.source_node, 
             snapshot.target_node, snapshot.checksum, snapshot.integrity_status, 
             json.dumps(snapshot.metadata))
        )
    return {"status": "success"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)