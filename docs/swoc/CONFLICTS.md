# Shared-file coordination

The initial 26 tasks have no overlapping declared write files. References are read context, not write ownership. Contributors must discuss additional shared edits before widening scope. Generated lockfiles, shared exports and new common test fixtures can still create incidental conflicts.

Later tasks below require a merge order even when their prerequisite issues are complete. Prefer one active owner of each core file and rebase after the first merge.

| Shared path | Candidate owners |
|---|---|
| `cognicore/backend/app.py` | BACK-01, SOC-07, BACK-02, BACK-04, BACK-05, BACK-06, BACK-07, BACK-08, BACK-10, BACK-11, BACK-12, BACK-13, BACK-15, GAME-06, PERF-02 |
| `cognicore/backend/schemas.py` | SOC-07, BACK-02, GAME-06 |
| `cognicore/backend/settings.py` | BACK-01, BACK-04, BACK-05, BACK-07 |
| `cognicore/contracts.py` | AI-06, AI-07, GAME-05 |
| `cognicore/memory/manager.py` | MEM-02, MEM-05 |
| `cognicore/persistence.py` | SDK-05, MEM-06, BACK-06, BACK-08, BACK-09, BACK-10, BACK-15, PERF-02 |
| `cognicore/planning/planner.py` | AI-02, AI-04, AI-05 |
| `cognicore/rag/vector_store.py` | SDK-04, MEM-02, MEM-03, MEM-04, MEM-05, MEM-07 |
| `cognicore/relationships/manager.py` | SDK-03, SOC-04 |
| `cognicore/rumors/rumor_system.py` | SOC-02, SOC-05 |
| `cognicore/simulation/orchestrator.py` | AI-05, AI-06, AI-07, SOC-04, GAME-04 |
| `cognicore/state.py` | AI-04, AI-07, MEM-04, SOC-04, SOC-05, BACK-09, GAME-04, GAME-05 |
| `examples/scenarios/ravenwood.json` | GAME-01, GAME-07 |
