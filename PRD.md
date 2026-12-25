# PRD: Data Lineage Integrity Snapshotter (DLIS)

## 1. Executive Summary & Problem-Solution Fit
**DLIS** is a lightweight, non-intrusive middleware designed to intercept data frames at critical pipeline junctions. It solves the "silent failure" problem in ETL/ELT pipelines where schema evolution (e.g., column type casting, null-rate spikes) or distribution drift (e.g., feature value range shifts) occurs without triggering pipeline exceptions. By generating immutable statistical fingerprints and schema signatures, DLIS provides an audit trail that enables deterministic reproducibility and proactive alerting for downstream ML model degradation.

## 2. Target Personas & Core User Stories
*   **ML Engineer:** "As an MLE, I want to compare the distribution of my training set against the current inference stream so that I can trigger automated retraining when feature drift exceeds a defined threshold."
*   **Data Engineer:** "As a Data Engineer, I want to detect silent schema changes (e.g., `int` to `float` or `null` rate increases) at the ingestion layer so that I can prevent downstream pipeline crashes."
*   **Data Scientist:** "As a Data Scientist, I want to query the history of a dataset's statistical properties so that I can verify the integrity of historical training snapshots."

## 3. MoSCoW Feature Matrix

| Priority | Feature | Description |
| :--- | :--- | :--- |
| **P0** | Schema Hashing | Deterministic hashing of column names, types, and nullability. |
| **P0** | Moment-based Fingerprinting | Capture count, mean, std, min, max, and quantiles (0.25, 0.5, 0.75). |
| **P0** | SQLite Audit Log | Local, ACID-compliant storage of snapshots with temporal indexing. |
| **P1** | Drift Alerting Engine | Threshold-based comparison logic (e.g., KS-test or PSI) against baseline. |
| **P1** | FastAPI Dashboard | Lightweight UI to visualize schema diffs and distribution trends. |
| **P1** | Python Decorator API | `@snapshot(stage_name="...")` for seamless integration into existing pipelines. |
| **P2** | S3/GCS Export | Ability to sync local SQLite logs to cloud storage for team-wide visibility. |
| **P2** | Custom Metric Hooks | User-defined statistical functions for domain-specific validation. |

## 4. Non-Functional Requirements
*   **Latency (p95):** Snapshot generation for a 1M row dataset must not exceed 200ms.
*   **Memory Footprint:** Must operate in-place using streaming iterators or chunked processing; peak memory overhead < 50MB regardless of dataset size.
*   **Offline-Readiness:** Zero external network dependencies; all operations must function in air-gapped environments.
*   **Storage Efficiency:** Fingerprints must be stored as compressed JSON blobs within SQLite, targeting < 10KB per snapshot.
*   **Compatibility:** Python 3.11+; native support for `pandas.DataFrame`, `polars.DataFrame`, and `numpy.ndarray`.

## 5. Quantitative Success Metrics & KPIs
*   **Detection Latency:** Time elapsed between data ingestion and drift alert generation (< 500ms).
*   **Pipeline Overhead:** Total pipeline execution time increase must be < 2% when DLIS is active.
*   **False Positive Rate:** Drift alerts must maintain a precision > 90% against synthetic drift injection tests.
*   **Storage Growth:** SQLite database size must remain < 500MB for 10,000 snapshots (achieved via aggressive pruning/aggregation policies).
*   **Adoption Rate:** Number of pipeline stages instrumented per repository (Target: > 80% of critical path stages).