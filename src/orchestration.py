"""Local, paired comparisons. No provider SDKs or automatic tool calls."""
from dataclasses import dataclass
from statistics import median
import math
import vault

GUIDES = {
    "Retrieval": ("Keyword search", "Mark the correct passage for each question.",
        "Compare retrieval with the same source set. Include an unanswerable question.",
        "Check citations and flag unsupported answers."),
    "Classification": ("Simple rules", "Label synthetic examples before scoring outputs.",
        "Use the same held-out cases and include ambiguous examples.",
        "Review misses and false positives separately."),
    "Coding": ("Manual patch", "Write failing tests that define the expected behavior.",
        "Try each approach on the same clean copy. Include invalid input.",
        "Run identical tests and inspect changes for unintended behavior."),
    "Writing": ("Fixed outline", "List the facts, audience and required tone.",
        "Draft from the same fictional brief. Include a missing fact.",
        "Check accuracy and count human edits. Never publish automatically."),
    "Workflow": ("Manual checklist", "Specify inputs, expected outputs and required approvals.",
        "Simulate each approach on the same examples, including a duplicate and an empty input.",
        "Check for skipped approvals, duplicate actions and false success reports."),
}
PRIORITIES = ("Speed", "Cost", "Fewer edits")
OUTCOMES = ("Pass", "Fail", "Critical miss")


@dataclass(frozen=True)
class Study:
    id: int
    goal: str
    category: str
    baseline: str
    candidate: str
    criterion: str
    priority: str


def setup(db):
    db.execute("""CREATE TABLE IF NOT EXISTS comparison_study(
        id INTEGER PRIMARY KEY AUTOINCREMENT, goal TEXT, category TEXT,
        baseline TEXT, candidate TEXT, criterion TEXT, priority TEXT)""")
    db.execute("""CREATE TABLE IF NOT EXISTS comparison_case(
        study INTEGER, example TEXT COLLATE NOCASE, observed TEXT,
        a_result TEXT, a_seconds REAL, a_cost REAL, a_edits INTEGER,
        b_result TEXT, b_seconds REAL, b_cost REAL, b_edits INTEGER,
        PRIMARY KEY(study,example), FOREIGN KEY(study) REFERENCES comparison_study(id))""")


def check(value,limit):
    value=vault.clean(value)
    if not value or len(value)>limit or vault.restricted(value):
        raise ValueError(f"Use a short, non-sensitive fictional label (1–{limit} characters).")
    return value


def create(db,goal,category,baseline,candidate,criterion,priority):
    if category not in GUIDES or priority not in PRIORITIES:
        raise ValueError("Select a task type and a priority.")
    a,b=check(baseline,48),check(candidate,48)
    if a.casefold()==b.casefold():
        raise ValueError("Give the two approaches different names or version labels.")
    with db:
        return db.execute("""INSERT INTO comparison_study(goal,category,baseline,candidate,criterion,priority)
            VALUES(?,?,?,?,?,?)""",(check(goal,100),category,a,b,check(criterion,180),priority)).lastrowid


def studies(db):
    return [Study(*row) for row in db.execute("SELECT * FROM comparison_study ORDER BY id DESC")]


def plan(s):
    _,define,run,verify=GUIDES[s.category]
    return (f"#{s.id}   {s.goal}\n{s.baseline}  vs  {s.candidate}   /   {s.priority}\n\n"
            f"1   Define\n{define}\nPass rule: {s.criterion}\n\n"
            f"2   Compare\n{run}\nRecord both outcomes for each case, including failures.\n\n"
            f"3   Check\n{verify}\n\n4   Decide\nReview critical misses first, then passes, then {s.priority.lower()}.")


def validate(row):
    outcome,seconds,cost,edits=row
    try:
        seconds,cost,edits=float(seconds),float(cost),int(str(edits))
    except (ValueError,TypeError,OverflowError):
        raise ValueError("Enter seconds, USD cost and a whole number of edits for both approaches.") from None
    if (outcome not in OUTCOMES or not 0<seconds<=86400 or not 0<=cost<=1000000 or
            not 0<=edits<=1000000 or not all(map(math.isfinite,(seconds,cost)))):
        raise ValueError("Select both outcomes. Use positive seconds and nonnegative costs and edits.")
    return outcome,seconds,cost,edits


def record(db,study,example,a,b):
    if not db.execute("SELECT 1 FROM comparison_study WHERE id=?",(study,)).fetchone():
        raise ValueError("Choose a comparison first.")
    params=(study,check(example,64),vault.today().isoformat(),*validate(a),*validate(b))
    with db:
        db.execute("INSERT INTO comparison_case VALUES(?,?,?,?,?,?,?,?,?,?,?)",params)


def cases(db,s):
    return db.execute("""SELECT example,observed,a_result,a_seconds,a_cost,a_edits,
        b_result,b_seconds,b_cost,b_edits FROM comparison_case WHERE study=? ORDER BY rowid""",(s.id,)).fetchall()


def report(db,s):
    rows=cases(db,s)
    if not rows:
        return plan(s)+"\n\nNo trials yet. Add one paired case to start."
    def stats(start):
        return (sum(r[start]=="Pass" for r in rows),sum(r[start]=="Critical miss" for r in rows),
                median(r[start+1] for r in rows),math.fsum(r[start+2] for r in rows),sum(r[start+3] for r in rows))
    a,b=stats(2),stats(6)
    index=2+PRIORITIES.index(s.priority)
    if a[1] or b[1]:
        decision="Hold. Investigate each critical miss before choosing either approach."
    elif len(rows)<3:
        decision="Exploratory only. Record at least three distinct cases before comparing."
    elif a[0]!=b[0]:
        decision=f"{s.baseline if a[0]>b[0] else s.candidate} had more passes. Review the failed cases."
    elif a[0]!=len(rows):
        decision="Both approaches failed cases. Revisit the pass rule and inspect the failures."
    elif math.isclose(a[index],b[index]):
        decision=f"No difference on the chosen priority ({s.priority})."
    else:
        winner=s.baseline if a[index]<b[index] else s.candidate
        decision=f"{winner} leads on {s.priority.lower()} with equal passes. Validate on new cases."
    lines=[f"#{s.id}   {s.goal}   /   {len(rows)} paired cases",f"Pass rule: {s.criterion}",decision]
    for name,(passed,misses,seconds,cost,edits) in ((s.baseline,a),(s.candidate,b)):
        lines.append(f"{name}\n{passed}/{len(rows)} passes   ·   {misses} critical misses\n"
                     f"{seconds:g}s median   ·   USD {cost:.6g} total   ·   {edits} edits")
    lines.append("Evidence   /   baseline first, candidate second")
    for r in rows:
        lines.append(f"{r[0]}   ·   {r[1]}\n"+"\n".join(
            f"{r[i]}   {r[i+1]:g}s   USD {r[i+2]:.6g}   {r[i+3]} edits" for i in (2,6)))
    return "\n\n".join(lines)


def demonstration():
    import sqlite3
    from contextlib import closing
    with closing(sqlite3.connect(":memory:")) as db:
        setup(db)
        key=create(db,"Fictional policy lookup","Retrieval","Keyword search","Ranked search",
                   "Cite the correct passage or decline unsupported questions.","Speed")
        for label,x,y in (("Exact phrase",2,1),("Synonym",6,3),("Missing passage",4,2)):
            record(db,key,label,("Pass",x,0,1),("Pass",y,0.01,0))
        study=studies(db)[0]
        return "EXAMPLE ONLY   /   No saved data\n\n"+report(db,study).replace("#1   ","",1)
