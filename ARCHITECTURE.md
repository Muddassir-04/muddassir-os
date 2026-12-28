# Architecture

```mermaid
flowchart TD
  A[Main editor] --> B[Suggest labels]
  B --> C[Human review]
  C --> D[(SQLite)]
  E[Quick entry] --> D
  D --> F[Offline recall]
  D --> G[Daily and weekly review]
  G --> H[Selected Word export]
  I[Approved personal tab] --> J[Preview topic tags]
  J --> K[Explicit send to loopback]
  K --> L[(Interest and activity tables)]
  L --> M[Practice suggestions]
```

Both database symbols refer to tables in the same SQLite file. Reports use dated notes. Activity tags can influence practice suggestions but never count as completed work.

| Path | Responsibility |
| --- | --- |
| [src/dashboard.py](src/dashboard.py) | Thirty-day aggregates and responsive desktop layout |
| [src/desk.py](src/desk.py) | Main editor, storage and history |
| [src/cockpit.py](src/cockpit.py) | Floating widget, dashboard and review schedule |
| [src/organizer.py](src/organizer.py) | Rule-based labels |
| [src/recall.py](src/recall.py) | Offline ranking and evidence display |
| [src/privacy.py](src/privacy.py) | Text and path screening |
| [bridge/](bridge/) | Optional Chromium extension |
| [src/memory.py](src/memory.py) | Loopback receiver and local import |
| [src/workflow.py](src/workflow.py) | Selected report export and experiment backlog |
| [src/chief.py](src/chief.py) | Review windows, drafts, scoring and experimental retrieval |

The launcher uses a separate demo data directory. CLI and MCP use a different root under local app data. Automatic reviews require an open desktop session. They use India time and update the latest due daily and Friday windows.


## Practice priority rules

For each topic over the last 30 days, add three points per explicit blocker note (up to two notes), one per distinct provider with a question or possible blocker, and one if any possible blocker was seen. Work and learning notes change the exercise prompt. Observation dates are not original conversation dates. No scores are written to disk.

The isolated page script holds a WeakMap from message nodes to a random event ID and a signature of inferred tags. The popup forwards the ID unchanged after approval. SQLite enforces uniqueness per provider, event and topic. A reused node with identical labels can undercount an edit. Rebuilt nodes can overcount it. The script retains neither prompt text nor persistent prompt fingerprints.
