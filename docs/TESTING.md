# Offline test protocol

Use Windows with Python 3.11+ including Tk, a desktop session, and Node 18+. The suites use standard libraries. Run from the repository root in PowerShell with a disposable, non-synced temporary directory. Do not load the extension, start the listener, pair accounts or enable models.

```powershell
$env:PYTHONPATH = (Resolve-Path src).Path
$env:MUDDASSIR_OFFLINE_AI = '0'
python -B -S -m unittest discover -s tests -v
node tests/test_bridge.cjs
node tests/test_popup.cjs
node tests/test_pipeline.cjs
```

Expect 30 Python tests and three successful Node exits. JavaScript checks may be silent on success. The Tk tests create temporary windows. The migration rehearsal uses a disposable database. No existing personal database is needed.

| Check | Evidence | Limit |
| --- | --- | --- |
| Organizer and recall | Synthetic labels and ranked results | No assessment of model quality |
| Database | Duplicate handling and migration on a copy | No real user data |
| Word export | Selected XML and restricted-text rejection | No compatibility guarantee for every editor |
| Extension | Mock DOM, popup and metadata validation | No live provider login |
| Model routing and MCP | Fake responses and in-process calls | No live model or external client |

For a visible demonstration follow the [README](../README.md).
