# AGENTS.md: Data Lineage Integrity Snapshotter (DLIS)

## 1. Project Overview & Core Mission
The **Data Lineage Integrity Snapshotter (DLIS)** is a high-performance, immutable audit engine designed to capture, hash, and verify state transitions across distributed data pipelines. 

**Core Mission:** To provide a cryptographically verifiable "source of truth" for data lineage. Agents must ensure that every snapshot is atomic, idempotent, and traceable to a specific schema version. The system treats data lineage as a directed acyclic graph (DAG) where nodes represent state snapshots and edges represent transformation logic.

---

## 2. Local PowerShell Commands
All agents must utilize the following commands for environment management. Ensure execution from the project root.

*   **Setup:** `./scripts/init.ps1` (Installs venv, syncs `requirements.txt`, configures git hooks).
*   **Test:** `pytest tests/ --cov=src --cov-report=term-missing --durations=10`
*   **Run:** `python -m dlis.cli --config ./config/prod.yaml --mode snapshot`
*   **Lint:** `ruff check . && mypy src/ --strict`
*   **Format:** `black . && isort .`

---

## 3. Engineering Invariants
Agents are bound by the following non-negotiable constraints:

*   **Zero-Placeholder Mandate:** No `TODO`, `FIXME`, or `// TODO` comments are permitted in production code. If a feature is incomplete, the code must raise `NotImplementedError` with a specific tracking issue ID.
*   **Typing Strictness:** All functions must include PEP 484 type hints. `Any` is strictly forbidden unless explicitly justified in a PR comment. Use `Protocol` or `TypeVar` for generic abstractions.
*   **Line Endings:** The repository enforces `LF` (Line Feed) exclusively. Agents must configure their environment to prevent `CRLF` injection.
*   **Immutability:** Data structures representing lineage snapshots must be defined as `frozen=True` dataclasses or `NamedTuple`.
*   **Error Handling:** No bare `except:` blocks. All exceptions must be caught by specific type and logged via the standard `logging` module with contextual metadata.

---

## 4. Self-Healing & Error Recovery Protocol
When an agent encounters a failure (e.g., CI/CD regression or runtime exception), it must follow this recursive recovery loop:

1.  **Traceback Analysis:** Extract the stack trace and identify the root cause (e.g., `AttributeError`, `ValidationError`).
2.  **State Isolation:** Create a minimal reproduction script in `tests/repro/` that triggers the failure in isolation.
3.  **Hypothesis Testing:**
    *   Verify if the failure is due to a schema mismatch (check `src/schema/`).
    *   Verify if the failure is due to a race condition (check `src/concurrency/`).
4.  **Correction:** Apply the fix, ensuring that the `repro` script is converted into a permanent regression test.
5.  **Verification:** Run `pytest` on the specific test module before committing.
6.  **Documentation:** If the error was systemic, update the `ARCHITECTURE.md` to reflect the constraint that was violated.

---

## 5. Definition of Done (DoD) Quality Gate
A task is only considered "Done" when the following criteria are met:

*   **Coverage:** Unit test coverage is ≥ 95% for the modified module.
*   **Static Analysis:** `mypy --strict` returns zero errors.
*   **Documentation:** All public-facing APIs (classes, methods, functions) contain Google-style docstrings.
*   **Performance:** Execution time for the snapshot operation does not exceed the baseline by > 5% (verified via `pytest-benchmark`).
*   **Security:** No sensitive credentials or hardcoded paths exist in the codebase.
*   **Peer Review:** The code has been reviewed against the `ARCHITECTURE.md` design patterns by an independent agent or human lead.
*   **Clean Exit:** The code passes all integration tests in a clean, ephemeral environment.