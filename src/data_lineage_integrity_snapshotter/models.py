from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime
import uuid

class ColumnStats(BaseModel):
    mean: Optional[float] = None
    std: Optional[float] = None
    null_ratio: float
    cardinality: int
    min: Optional[float] = None
    max: Optional[float] = None

class Snapshot(BaseModel):
    snapshot_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    pipeline_name: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    schema_hash: str
    column_stats: Dict[str, ColumnStats]
    metadata: Dict[str, Any] = {}

class DriftReport(BaseModel):
    pipeline_name: str
    detected_at: datetime = Field(default_factory=datetime.utcnow)
    drift_details: Dict[str, str]
    is_critical: bool