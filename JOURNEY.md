# Building Muddassir OS

These are retrospective notes from the private prototype. The public Git history starts with the first sanitized preview.

## 19 December 2026 · Where did I leave that decision?

I wanted a single place to capture work without interrupting it. A folder of Markdown files helped with long-term context, but recurring updates needed dates and categories. I moved daily entries into SQLite. A same-day duplicate check made it safer to paste a note twice.

## 20 December · When a chat is a weak signal

The extension recognized a standalone chat but counted zero prompts on a project page. A different layout was enough to break extraction. I added synthetic page fixtures and kept chat topics separate from work records. Asking how to build a classifier is evidence of interest. It does not establish that I built one.

## 22 December · A privacy trade-off

Background capture was convenient, but a browser profile can contain more than one account. I replaced automatic scanning in the public prototype with an explicit preview and send step. The extension still cannot verify account ownership. I also separated the demo database from the code and kept model access off by default.

## 25 December · A failing test worth keeping

The Word export screen rejected restricted text. Calling the underlying writer directly still produced a document. I reproduced that with a fictional marker, moved the check into the writer and kept a [regression test](tests/test_integration.py). A second lesson came from the desktop. Global shortcut registration failed in the test environment, so the widget also opens from an in-app key.

## 28 December · Making the offline path useful

A local inference experiment raised an unresolved telemetry concern. I kept the model disabled and focused on what could work offline. The organizer suggests labels and waits for review. Recall maps related terms such as workflow and automation and retains the date of each match.

## 28 December 2026 · What counts as a plan?

A search for “planned automation” could return completed work about the same workflow. The index grouped terms under “planned” while the status filter expected “plan”. Using a common label fixed that mismatch. The new briefing keeps each source label visible and asks whether an older blocker still matters.

The expected record appeared in the first three matches for all six hand-picked queries in the [fixture](tests/test_briefing.py). This is a regression check. A larger comparison with plain keyword search is still open.

## 28 December 2026 · When a retry looks like a new interest

A second preview used to assign a new random ID to every message. SQLite correctly saved those IDs as new events. I moved ID assignment to the page and used weak references to message blocks. Retrying a preview no longer requires storing a copy of the prompt. A rebuilt message can still receive a new ID.

A ranking test asks which topic to practice if one assistant has ten coding questions and two assistants each have one retrieval question. Retrieval now ranks first. This is a way to choose a practice exercise, not a judgment about competence.

## 28 December 2026 · What should an activity bar count?

One fictional Claude message carried two tags. Counting topic rows would have turned it into two interactions. The new dashboard counts the event once and keeps learning notes separate. It reads dates and counts without reading the body of each note.

I also wanted the desk to work beside an editor. At smaller widths the chart gives way to a text summary under Activity. The [layout tests](tests/test_dashboard.py) exercise three widths and check both workspace shortcuts.

## Next experiment

Build a small set of fictional queries with known answers. Compare exact keyword search against the current synonym ranking. Track whether the right entry appears among the first three results and how often a plan is mistaken for completed work.

For each future entry, use the [milestone template](docs/MILESTONE.md).

## 2026-12-28 — How do I choose between two tools?

I wanted to know whether faster answers were worth extra corrections. The new comparison screen uses the same examples for both tools. I check critical misses first and only use speed, cost or edits to break a perfect tie. The decision stays separate from memory until I confirm it. The example uses fictional results. Live model performance remains unknown.

## 2026-12-29 — Connecting reviewed summaries

Repeating a prompt across tools can look like a recurring interest. I now collapse duplicate wording before checking for shared topics. Each suggestion shows two sources so I can judge the connection. Keyword matches can miss paraphrases or link unrelated work. No live accounts are connected.

## 2026-12-29 — Measuring progress without counting imports as work

Importing an old achievement today could make this week look unusually productive. I used source dates for the weekly comparison and tested a week spanning New Year. The dashboard keeps practice evidence separate from suggested experiments. Clicking a citation opens the reviewed memory.

## 2026-12-29 — Reviewing multiple assistants together

A second export used to replace the first preview. Now I can review both in one session. The queue checks the full message before splitting multiline updates, so a blocked message cannot contribute a seemingly harmless fragment. I chose session-only duplicate checks to avoid retaining fingerprints of private prompts.

## 2026-12-29 — A shorter morning plan

I gave tomorrow’s deadlines priority over undated blockers. After seven days without an edit the briefing asks whether an item is still active. A quiet week alone cannot establish that a commitment was neglected. I tested the ordering across New Year and verified that suggestions leave the database unchanged.

## 2026-12-29 — Following a skill across projects

I wanted to compare a lesson in one project with a decision in another. Selecting a topic now exposes the exact word behind each link. A synthetic desktop test selected a project, followed its memory ID and checked that refreshing removed deleted records.

## 2026-12-29 — From reading to practice

I wanted a way to turn a lesson into a measurable exercise. The Career tab suggests a small test and points back to a reviewed record. Missing evidence alone cannot establish a skill gap.

## 2026-12-29 — Testing an opportunity

I connected recurring themes to a small experiment. A synthetic test improved from three passes to nine but introduced a critical miss. The tracker correctly recorded a missed target.

## 2026-12-30 — Keeping the writing separate from the evidence

The planner shows relevant memory IDs beside a hook but starts new drafts blank. I tested that edits clear approval, competing changes cannot silently overwrite a draft, and repeating the same wording on another day is blocked.

## 2026-12-30 — Choosing a tool for another test

In a fictional comparison, the fastest approach cost more and needed more edits. Switching priorities changed the suggestion. A critical miss stopped selection even when the other approach passed.

## 2026-12-30 — When a preview arrives late

I simulated stopping a preview before the page returned results and switching chats while scanning. Both cases now leave Save disabled. Mixed layouts also exposed a problem with stopping at the first matching selector. The scanner now checks multiple selectors and collapses nested matches.

## 2026-12-31 — Faster capture

I separated actions on the current draft from navigation between saved views. I checked the main controls at three widths and tested that a failed keyboard save keeps the draft in place.
