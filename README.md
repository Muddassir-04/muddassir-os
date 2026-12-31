# Muddassir OS

**A Windows desktop lab for turning scattered notes into a searchable work log.**

I use several AI assistants. A week later, I can usually remember the question I asked, but I have to dig through chats to find out what I actually tried. I built Muddassir OS to keep a record of that distinction.

[Engineering journal](JOURNEY.md) · [Architecture](ARCHITECTURE.md) · [Roadmap](ROADMAP.md) · [Privacy and security](SECURITY.md)

### Try the two-minute demo

Use a disposable, non-synced Windows directory with Python 3.11+ and Tk. The desktop demo uses the Python standard library. Use fictional data only.

```powershell
git clone https://github.com/Muddassir-04/muddassir-os.git
cd muddassir-os
python -B -S src/Muddassir.pyw
```

Paste the [example notes](examples/demo.txt) into the main editor.

> I tested a baseline on 20 fictional cases.<br>
> I learned why recall changes with the threshold.<br>
> Tomorrow I will compare workflow latency.

1. Click **Organize**. Review the proposed labels and select **Save reviewed lines**.
2. Click **Ask memory**, type `planned automation` and check the result. The workflow comparison should be labeled **PLAN**. The completed baseline should stay out of this search.
3. Open **Today** to see completed work, learning and plans separately. Use **F8** in the app for quick entry. Quick entry saves directly on Enter.

### Daily briefing

Open **Briefing** to revisit your latest plan or blocker from the past seven days. The desk also opens on this view. It links up to three related notes from the last 30 days using shared terms and synonyms. Dates use India time. A match is a prompt to review the evidence, never an automatic status change.

### Where to practice next

Open **Chief of Staff → Practice priorities**. The 30-day view groups approved question and possible-blocker tags by topic and assistant. It shows your own work and learning notes separately. Repeated questions on one platform increase its visible total without continually raising its priority.

Browser capture requires confirmation, preview and explicit sending. Reloads and rebuilt pages can still duplicate counts. Use fictional chats only.

### Activity dashboard

The wide layout shows daily learning entries and a count of captured events per assistant. Select **Activity** for a text summary at any window width. A prompt tagged with three topics still counts as one event. Dates reflect when the app recorded the activity. Use **Refresh activity** after a chat import.

Open **Experiment lab** or **LinkedIn studio** from the sidebar. The latter creates fictional local drafts only. Choose **Unpin** on the floating widget when you want other windows to cover it.

### What runs today

| Component | Behavior |
| --- | --- |
| Desktop | Tkinter desk, floating widget and SQLite persistence |
| Organizer | Editable suggestions from rules. Ambiguous sentences can stay unclassified. |
| Recall | Ranked keyword and synonym matches with original dates and labels |
| Reviews | Private daily and weekly previews, optional snapshots and selected Word exports |
| Browser prototype | User-initiated preview of topic tags from supported sites |
| Experiments | Compare paired trials and flag added critical misses for human review |

**Public preview v0.24.0** · Model inference is disabled in the launcher. Semantic retrieval, MCP and voice code are experimental. The demo does not require accounts, email access or cloud inference. It cannot reconstruct full chat histories.

### Development

See [testing instructions](docs/TESTING.md) for the 32 Python checks and three JavaScript suites. Record each milestone in the [journal](JOURNEY.md) and [changelog](CHANGELOG.md). Keep personal data, model files and generated reports out of Git.

The database is unencrypted and sits outside this checkout. Read [SECURITY.md](SECURITY.md) before trying any integrations.

### Compare two approaches offline

Open **Daily desk → AI Orchestration → Example** for a fictional comparison. Record paired results manually. A critical miss blocks a recommendation. With fewer than three pairs, results are exploratory. Save a decision to Memory only after review.

Use **Memory** to review fictional imports. Morning and evening briefings link back to evidence and switch at 17:35 IST. Model calls are blocked even when the environment requests them.

### Find shared topics

Open Memory → Shared topics. Use distinct approved fictional summaries under the same project from two assistants. Matching keywords cover retrieval, orchestration, evaluation, Python and writing. The briefing shows one match with two citations and a suggested next step. Duplicate wording counts once.

### Personal Intelligence

Open Daily desk → Intelligence. Week compares the last seven calendar days including today in India with the prior seven. Each reviewed lesson or achievement counts once by source date. Undated records stay out of Week and LinkedIn. Click a highlighted M number to inspect its memory, then refresh after edits.

Open work sorts outstanding tasks and blockers by due date. Skills and Experiments use keyword matches across all dates. LinkedIn shows private reflection prompts only. Use fictional examples throughout the demo.

### Review multiple exports

Open Memory, choose the assistant and use Preview export with a small fictional JSON or ZIP. Repeat for another assistant. Queue holds up to 200 suggestions until Memory closes. Explicit multiline updates may become separate suggestions. Check the source and label, write your own summary and approve each item individually. Switching selections discards unsaved edits.

Duplicate checks compare normalized wording, provider and source day within pending items. They do not track previously dismissed or summarized prompts. Capture history shows local counts and last browser topic dates only. Browser previews remain topic-only. Live provider formats and connections are unverified.

### Daily priorities

The morning briefing ranks up to three open reviewed items. Overdue and due-today commitments come first, then tomorrow’s deadlines, other blockers, items unchanged for seven days and remaining tasks. Click an M number to review its source.

Both briefings can suggest one practice exercise from the last 30 days using the source date or, if unknown, the save date. Two distinct questions or open blockers matching a keyword topic within a project can suggest an experiment. Wording differences can produce false matches. Nothing is scheduled or created.

### Knowledge graph

Open Daily desk → Intelligence → Knowledge graph. Topics shared across more projects appear first. Select a project node to filter the timeline or the topic node to compare projects. Each entry shows the matched word, project, source and review state. Select its M number to inspect the memory. Refresh after edits.

Links use the same five keyword groups as Shared topics. They can miss synonyms and do not imply proficiency or causation. The timeline uses source dates, places undated memories last and shows the current version of each record. No separate graph database is written.

### Career practice

Open Intelligence → Career. Reviewed entries from the last 30 days match five AI/ML tracks by keyword. Undated entries use save dates. Open blockers come first, then tracks without a recorded achievement. Counts reflect records and can overlap across tracks. Select an M number to inspect the suggested focus.

### Projects

Open Intelligence → Projects. Two distinct reviewed questions, ideas or open blockers matching a skill in one project can suggest a test. Check the memory IDs before approving. Saving copies the project title and test plan into the existing local tracker. These persist independently of the memories. Effort and prerequisites are template estimates.

Select Start testing. Manually compare the same ten fictional cases and enter baseline passes, trial passes and new critical misses. Save result records whether passes increased without new critical misses. This small check cannot establish real impact.

### Editorial planner

LinkedIn studio → Create draft opens a private editor. Choose or enter a date and press Load date. One local plaintext draft per day. Topic suggestions use reviewed lessons and achievements. Repeated topics within 13 days either side get a warning. Story, carousel and infographic prompts are templates. Review every draft manually. Filters cannot guarantee privacy. No publishing or scheduling.

### Tool advisor

AI Orchestration → Advisor compares one saved study at a time. Only confirm approaches independently verified for offline use. Confirmations reset on study change. Three or more paired examples are required. Any critical miss stops selection. Eligible approaches must pass every case. Compare median seconds, total USD or total edits. The manual workflow runs no models and the advisor cannot verify privacy or generalize beyond entered results.

### Capture reliability

Extension 1.6 checks the active tab and URL after preview and before each local transfer. Stop invalidates pending work but cannot recall an in-flight request. Acknowledgements include ignored duplicates. Reloads can still duplicate counts. Tests use synthetic pages only. Live layouts and pairing remain unverified.

### Daily desk shortcuts

Ctrl+L focuses Quick note in the main window. Enter separates notes. Ctrl+Enter saves directly. Choose Organize first for label review. Find related uses the editor text without saving it. Briefing follows local India time and switches at 17:35. Morning and Evening pin a preview. Activity opens the 30-day summary even when the chart is hidden.
