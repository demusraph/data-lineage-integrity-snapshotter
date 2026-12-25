import unittest
import pandas as pd
import numpy as np
from pydantic import ValidationError
from datetime import datetime
from data_lineage_integrity_snapshotter.models import ColumnStats, Snapshot, DriftReport
from data_lineage_integrity_snapshotter.core import FingerprintEngine, IntegrityManager

class TestValidation(unittest.TestCase):

    def setUp(self):
        self.engine = FingerprintEngine()
        self.manager = IntegrityManager(threshold=0.1)

    def test_column_stats_validation_success(self):
        """Test valid ColumnStats instantiation."""
        stats = ColumnStats(null_ratio=0.0, cardinality=10, mean=5.0, std=1.0, min=0.0, max=10.0)
        self.assertEqual(stats.cardinality, 10)
        self.assertEqual(stats.mean, 5.0)

    def test_column_stats_missing_required_fields(self):
        """Test that missing required fields raises ValidationError."""
        with self.assertRaises(ValidationError):
            # null_ratio is required
            ColumnStats(cardinality=5)

    def test_snapshot_schema_hash_consistency(self):
        """Test that identical dataframes produce identical schema hashes."""
        df1 = pd.DataFrame({'a': [1, 2], 'b': [3.0, 4.0]})
        df2 = pd.DataFrame({'a': [10, 20], 'b': [30.0, 40.0]})
        hash1 = self.engine.compute_schema_hash(df1)
        hash2 = self.engine.compute_schema_hash(df2)
        self.assertEqual(hash1, hash2)

    def test_snapshot_invalid_data_types(self):
        """Test that Snapshot rejects invalid types for column_stats."""
        with self.assertRaises(ValidationError):
            Snapshot(
                pipeline_name="test",
                schema_hash="abc",
                column_stats="invalid_type"  # Should be a dict
            )

    def test_drift_detection_logic(self):
        """Test drift detection identifies null ratio changes above threshold."""
        prev_stats = {"col1": ColumnStats(null_ratio=0.1, cardinality=5)}
        curr_stats = {"col1": ColumnStats(null_ratio=0.3, cardinality=5)}
        
        prev = Snapshot(pipeline_name="p", schema_hash="h1", column_stats=prev_stats)
        curr = Snapshot(pipeline_name="p", schema_hash="h1", column_stats=curr_stats)
        
        drift = self.manager.detect_drift(prev, curr)
        self.assertIn("col1", drift)
        self.assertTrue("Null ratio drift" in drift["col1"])

    def test_drift_detection_schema_mismatch(self):
        """Test that schema hash mismatch is detected."""
        prev = Snapshot(pipeline_name="p", schema_hash="hash1", column_stats={})
        curr = Snapshot(pipeline_name="p", schema_hash="hash2", column_stats={})
        
        drift = self.manager.detect_drift(prev, curr)
        self.assertEqual(drift.get("schema"), "Schema mismatch detected")

    def test_drift_detection_within_threshold(self):
        """Test that small changes do not trigger drift."""
        prev_stats = {"col1": ColumnStats(null_ratio=0.1, cardinality=5)}
        curr_stats = {"col1": ColumnStats(null_ratio=0.12, cardinality=5)}
        
        prev = Snapshot(pipeline_name="p", schema_hash="h1", column_stats=prev_stats)
        curr = Snapshot(pipeline_name="p", schema_hash="h1", column_stats=curr_stats)
        
        drift = self.manager.detect_drift(prev, curr)
        self.assertEqual(len(drift), 0)

    def test_drift_report_model_validation(self):
        """Test DriftReport model constraints."""
        report = DriftReport(
            pipeline_name="test",
            drift_details={"col": "error"},
            is_critical=True
        )
        self.assertTrue(report.is_critical)
        self.assertIsInstance(report.detected_at, datetime)

    def test_fingerprint_engine_numeric_stats(self):
        """Test that numeric stats are correctly computed for numeric columns."""
        df = pd.DataFrame({'a': [1.0, 2.0, 3.0]})
        snapshot = self.engine.generate_snapshot("test", df)
        stats = snapshot.column_stats['a']
        self.assertEqual(stats.mean, 2.0)
        self.assertEqual(stats.min, 1.0)
        self.assertEqual(stats.max, 3.0)

    def test_fingerprint_engine_non_numeric_stats(self):
        """Test that non-numeric columns do not have mean/std/min/max."""
        df = pd.DataFrame({'a': ['x', 'y', 'z']})
        snapshot = self.engine.generate_snapshot("test", df)
        stats = snapshot.column_stats['a']
        self.assertIsNone(stats.mean)
        self.assertIsNone(stats.std)
        self.assertEqual(stats.cardinality, 3)