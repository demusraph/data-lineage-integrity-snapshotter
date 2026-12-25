import unittest
import pandas as pd
import numpy as np
from data_lineage_integrity_snapshotter.core import FingerprintEngine, IntegrityManager
from data_lineage_integrity_snapshotter.models import Snapshot, ColumnStats

class TestBoundaries(unittest.TestCase):
    """Exhaustive boundary testing for data lineage integrity logic."""

    def setUp(self):
        self.engine = FingerprintEngine()
        self.manager = IntegrityManager(threshold=0.05)

    def test_empty_dataframe_schema_hash(self):
        """Verify schema hash generation for empty dataframes."""
        df = pd.DataFrame({'a': [], 'b': []})
        hash_val = self.engine.compute_schema_hash(df)
        self.assertIsInstance(hash_val, str)
        self.assertEqual(len(hash_val), 64)

    def test_single_element_dataframe(self):
        """Verify stats calculation for single-row dataframes."""
        df = pd.DataFrame({'val': [10.0]})
        snapshot = self.engine.generate_snapshot("test", df)
        stats = snapshot.column_stats['val']
        self.assertEqual(stats.mean, 10.0)
        self.assertEqual(stats.cardinality, 1)
        self.assertEqual(stats.null_ratio, 0.0)

    def test_uniform_identical_values(self):
        """Verify standard deviation is zero for uniform datasets."""
        df = pd.DataFrame({'val': [5.0, 5.0, 5.0]})
        snapshot = self.engine.generate_snapshot("test", df)
        self.assertEqual(snapshot.column_stats['val'].std, 0.0)

    def test_all_null_column(self):
        """Verify handling of columns containing only null values."""
        df = pd.DataFrame({'val': [None, None, None]})
        snapshot = self.engine.generate_snapshot("test", df)
        self.assertEqual(snapshot.column_stats['val'].null_ratio, 1.0)
        self.assertEqual(snapshot.column_stats['val'].cardinality, 0)

    def test_negative_payoff_values(self):
        """Verify statistical calculations with negative numeric values."""
        df = pd.DataFrame({'val': [-10.0, -20.0]})
        snapshot = self.engine.generate_snapshot("test", df)
        self.assertEqual(snapshot.column_stats['val'].min, -20.0)
        self.assertEqual(snapshot.column_stats['val'].max, -10.0)

    def test_drift_threshold_boundary_exact(self):
        """Verify drift detection exactly at the threshold limit."""
        prev = Snapshot(pipeline_name="p", schema_hash="h", column_stats={"a": ColumnStats(null_ratio=0.1, cardinality=1)})
        curr = Snapshot(pipeline_name="p", schema_hash="h", column_stats={"a": ColumnStats(null_ratio=0.15, cardinality=1)})
        # 0.15 - 0.1 = 0.05. Threshold is 0.05. Should NOT trigger drift.
        drift = self.manager.detect_drift(prev, curr)
        self.assertEqual(len(drift), 0)

    def test_drift_threshold_boundary_exceeded(self):
        """Verify drift detection when threshold is slightly exceeded."""
        prev = Snapshot(pipeline_name="p", schema_hash="h", column_stats={"a": ColumnStats(null_ratio=0.1, cardinality=1)})
        curr = Snapshot(pipeline_name="p", schema_hash="h", column_stats={"a": ColumnStats(null_ratio=0.151, cardinality=1)})
        drift = self.manager.detect_drift(prev, curr)
        self.assertIn("a", drift)

    def test_schema_mismatch_detection(self):
        """Verify schema hash mismatch triggers drift report."""
        prev = Snapshot(pipeline_name="p", schema_hash="hash1", column_stats={})
        curr = Snapshot(pipeline_name="p", schema_hash="hash2", column_stats={})
        drift = self.manager.detect_drift(prev, curr)
        self.assertEqual(drift.get("schema"), "Schema mismatch detected")

    def test_large_cardinality_handling(self):
        """Verify cardinality count for large unique sets."""
        df = pd.DataFrame({'val': range(1000)})
        snapshot = self.engine.generate_snapshot("test", df)
        self.assertEqual(snapshot.column_stats['val'].cardinality, 1000)

    def test_missing_column_in_current_snapshot(self):
        """Verify drift logic ignores columns missing in current snapshot."""
        prev = Snapshot(pipeline_name="p", schema_hash="h", column_stats={"a": ColumnStats(null_ratio=0.0, cardinality=1)})
        curr = Snapshot(pipeline_name="p", schema_hash="h", column_stats={})
        drift = self.manager.detect_drift(prev, curr)
        self.assertEqual(len(drift), 0)

if __name__ == "__main__":
    unittest.main()