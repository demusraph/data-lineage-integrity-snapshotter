import hashlib
import json
import pandas as pd
import numpy as np
from typing import Dict, Any
from .models import Snapshot, ColumnStats

class FingerprintEngine:
    """Computes statistical and structural fingerprints for tabular data."""
    
    @staticmethod
    def compute_schema_hash(df: pd.DataFrame) -> str:
        schema_str = str(df.dtypes.to_dict())
        return hashlib.sha256(schema_str.encode()).hexdigest()

    @staticmethod
    def generate_snapshot(pipeline_name: str, df: pd.DataFrame) -> Snapshot:
        stats: Dict[str, ColumnStats] = {}
        
        for col in df.columns:
            series = df[col]
            null_ratio = series.isnull().mean()
            cardinality = series.nunique()
            
            col_stats = {
                "null_ratio": float(null_ratio),
                "cardinality": int(cardinality)
            }
            
            if pd.api.types.is_numeric_dtype(series):
                col_stats.update({
                    "mean": float(series.mean()),
                    "std": float(series.std()),
                    "min": float(series.min()),
                    "max": float(series.max())
                })
                
            stats[col] = ColumnStats(**col_stats)
            
        return Snapshot(
            pipeline_name=pipeline_name,
            schema_hash=FingerprintEngine.compute_schema_hash(df),
            column_stats=stats
        )

class IntegrityManager:
    """Handles drift detection logic between snapshots."""
    
    def __init__(self, threshold: float = 0.05):
        self.threshold = threshold

    def detect_drift(self, previous: Snapshot, current: Snapshot) -> Dict[str, str]:
        drift = {}
        
        if previous.schema_hash != current.schema_hash:
            drift["schema"] = "Schema mismatch detected"
            
        for col, stats in current.column_stats.items():
            if col in previous.column_stats:
                prev_stats = previous.column_stats[col]
                diff = abs(stats.null_ratio - prev_stats.null_ratio)
                if diff > self.threshold:
                    drift[col] = f"Null ratio drift: {diff:.4f}"
                    
        return drift