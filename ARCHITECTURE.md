# ARCHITECTURE.md: Data Lineage Integrity Snapshotter (DLIS)

## 1. High-Level System Topology
DLIS operates as a sidecar-compatible middleware library. It intercepts data frames or JSON payloads at pipeline boundaries, generates cryptographic/statistical fingerprints, and persists them to a local SQLite store.

```mermaid
graph TD
    subgraph "Pipeline Environment"
        P1[Pipeline Stage N] -->|Intercept| M[DLIS Middleware]
        M -->|Compute| F[Fingerprint Engine]
        F -->|Schema/Stats| DB[(SQLite Audit Log)]
    end
    subgraph "Observability Layer"
        DB --> API[FastAPI Service]
        API --> UI[Tailwind Dashboard]
    end
    M -.->|Drift Alert| Alert[Webhook/Log]
```

## 2. Tech Stack Rationale
*   **Python 3.11+**: Utilizes `Self` types, `TypedDict`, and improved `asyncio` performance for non-blocking I/O during snapshotting.
*   **Pydantic v2**: Core validation engine. Leverages Rust-based core for high-performance schema validation and serialization of complex data structures.
*   **FastAPI**: Asynchronous API layer for low-latency dashboard data retrieval.
*   **SQLite (with `aiosqlite`)**: Chosen for zero-configuration, ACID-compliant local storage. Ideal for audit trails where write-concurrency is low but read-integrity is paramount.
*   **Tailwind CSS**: Utility-first CSS for a lightweight, zero-build-step dashboard UI.
*   **Pandas/Polars (Optional Integration)**: Used for statistical fingerprinting (mean, std, null-counts, distribution histograms).

## 3. Module & Directory Layout
```text
dlis/
├── core/
│   ├── engine.py       # Fingerprint calculation logic
│   ├── schema.py       # Pydantic models for snapshots
│   └── integrity.py    # Drift detection algorithms
├── api/
│   ├── routes.py       # FastAPI endpoints
│   └── deps.py         # Dependency injection for DB
├── db/
│   ├── connection.py   # aiosqlite connection pooling
│   └── migrations.py   # Schema versioning
├── ui/
│   ├── templates/      # Jinja2 + Tailwind
│   └── static/         # Compiled CSS/JS
├── middleware/
│   └── pipeline.py     # Interceptor decorators/context managers
└── main.py             # Application entry point
```

## 4. Data Flow & Component Interaction
1.  **Capture**: The `PipelineMiddleware` intercepts the data payload.
2.  **Fingerprinting**:
    *   **Schema**: Pydantic v2 `model_json_schema()` extracts structural definitions.
    *   **Statistical**: The `FingerprintEngine` computes column-wise distributions (min, max, null-ratio, cardinality).
3.  **Persistence**: The `IntegrityManager` compares the current snapshot against the `N-1` record in SQLite.
4.  **Drift Detection**: If the delta exceeds a user-defined threshold (e.g., `null_ratio > 0.05`), a `DriftEvent` is emitted.
5.  **Visualization**: The FastAPI layer queries the SQLite store to render historical drift trends on the Tailwind dashboard.

## 5. Security & Boundary Isolation
*   **Data Minimization**: DLIS captures *metadata* and *statistical summaries* only. Raw PII/PHI is never persisted to the SQLite audit log.
*   **Boundary Isolation**: The middleware operates in a "fire-and-forget" mode. If the snapshotting process fails, the primary pipeline execution continues uninterrupted (fail-open design).
*   **SQLite Access**: The database is restricted to the local filesystem with strict `600` permissions.
*   **Injection Prevention**: All queries are parameterized via `aiosqlite` to prevent SQL injection during audit log retrieval.
*   **Environment Segregation**: Snapshot storage paths are configurable via environment variables, ensuring audit logs are stored outside of ephemeral container layers if required.