"""Local daily workflow. No external services or scheduled jobs."""
import privacy
from datetime import date
from xml.sax.saxutils import escape
from pathlib import Path
import zipfile, re

GROUPS = {"done":"Completed work","learned":"Learning","blocked":"Blockers","plan":"Planned work","idea":"Ideas for review","note":"Other observations"}
ANGLES = [
 ("qwen|alert|false positive|phishing","What does an alert reviewer still need after reading an AI summary?","Compare two fictional alerts with similar scores. Show one detail that changes the decision."),
 ("drift|recall|precision|evaluation","Which mistakes changed when the score stayed the same?","Use invented counts to compare the missed cases before and after a change."),
 ("agent|mcp|workflow|n8n|automation","How would you catch a successful run that did nothing?","Walk through an empty response and a check for the expected output."),
 ("rag|retriev","Did the model actually need the source?","Compare a question with and without its supporting passage."),
 ("python|api|test","Which test changed your implementation?","Show a minimal fictional input, the expected result and the check you would add.")
]
def ideas(rows):
    results=[]
    for pattern,hook,example in ANGLES:
        if any(re.search(pattern,s,re.I) for _,k,s in rows if k in ('done','learned','idea')):
            results.append(hook+'\n'+example)
    return '\n\n'.join(results) or 'No matching topic yet. Pick one lesson and illustrate it with a fictional example.'

def setup(db):
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS opportunities(id INTEGER PRIMARY KEY, day TEXT, problem TEXT, metric TEXT, state TEXT DEFAULT 'Proposed', UNIQUE(day,problem))")

def promote(db,day,problem,metric):
    if not problem.strip() or not metric.strip(): raise ValueError("Enter a problem and a measurable test.")
    with db:
        return db.execute('INSERT OR IGNORE INTO opportunities(day,problem,metric) VALUES(?,?,?)',(day,problem.strip(),metric.strip())).rowcount

def report(folder,day,selected):
    if not selected: raise ValueError("Select at least one entry for the report.")
    if any(privacy.BLOCK.search(text) for _,_,text in selected):
        raise ValueError("Restricted entry. Deselect before export.")
    folder=privacy.local_path(Path(folder).absolute())
    stamp=date.fromisoformat(day).strftime('%d-%m-%Y')
    heading=stamp+' learning doc'
    def para(text,size,color,bold=False):
        clean=escape(re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]','',text))
        return ('<w:p><w:pPr>'+('<w:keepNext/>' if bold else '')+
            '<w:spacing w:before="120" w:after="100" w:line="300"/></w:pPr><w:r><w:rPr>'+
            '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/>'+('<w:b/>' if bold else '')+
            f'<w:color w:val="{color}"/><w:sz w:val="{size}"/></w:rPr><w:t>{clean}</w:t></w:r></w:p>')
    body=para('PRIVATE LEARNING REVIEW',19,'08786C',True)+para(heading,38,'153746',True)
    for kind,title in GROUPS.items():
        items=[s for _,k,s in selected if k==kind]
        if items:
            body+=para(title,27,'08786C',True)
            for s in items: body+=para('•  '+s,23,'203746')
    doc='<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+body+'<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1200" w:bottom="1200" w:left="1300" w:right="1300"/></w:sectPr></w:body></w:document>'
    for i in range(10000):
        path=Path(folder)/(heading+('' if not i else f' ({i})')+'.docx')
        try:
            with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
                z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
                z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
                z.writestr('word/document.xml',doc)
            return path
        except FileExistsError: continue
    raise FileExistsError("Choose another folder.")

def panel(app,db,today,secret):
    import tkinter as tk
    from tkinter import ttk, filedialog, simpledialog, messagebox
    from tkinter.scrolledtext import ScrolledText
    setup(db)
    w=tk.Toplevel(app)
    w.title("Daily review  /  Private workspace")
    w.geometry("880x660")
    bar=ttk.Frame(w,padding=12)
    bar.pack(fill='x')
    ttk.Label(bar,text="Review date (India)").pack(side='left')
    day=ttk.Combobox(bar,state="readonly",values=sorted({today}|{r[0] for r in db.execute("SELECT DISTINCT stamp FROM notes")},reverse=True))
    day.set(today)
    day.pack(side='left',padx=10)
    ttk.Label(w,text="Select entries for Word. Ctrl-click for multiple. Nothing is selected by default.").pack()
    box=tk.Listbox(w,selectmode='extended',exportselection=False,height=9,font=('Segoe UI',11))
    box.pack(fill='x',padx=12,pady=8)
    buttons=ttk.Frame(w)
    buttons.pack()
    view=ScrolledText(w,wrap='word',font=('Segoe UI',11),padx=14,pady=12)
    view.pack(fill='both',expand=True,padx=12,pady=10)
    rows=[]
    def show(s):
        view.config(state='normal')
        view.delete('1.0','end')
        view.insert('end',s)
        view.config(state='disabled')
    def selected():
        return [rows[i] for i in box.curselection()]
    def preview(*_):
        show("WORD SELECTION\n\n"+'\n\n'.join(GROUPS[k]+'\n'+s for _,k,s in selected()))
    def load(*_):
        rows[:]=db.execute("SELECT rowid,kind,note FROM notes WHERE stamp=? ORDER BY rowid",(day.get(),)).fetchall()
        box.delete(0,'end')
        for _,k,s in rows: box.insert('end',k.upper()+'   /   '+s)
        show(('LINKEDIN IDEAS  /  Draft prompts only\n\n'+ideas(rows)) if rows else 'Save notes on the main screen first, then refresh.')
    def export():
        items=selected()
        if any(secret.search(s) for _,_,s in items):return show('Restricted entry. Deselect before export.')
        if not items: return show("Select entries first. Private notes stay out unless selected.")
        preview()
        folder=filedialog.askdirectory(parent=w,title="Choose a private folder for the Word report")
        if folder:
            try: show("Saved locally\n"+str(report(folder,day.get(),items)))
            except (OSError,ValueError) as e: messagebox.showerror("Export failed",str(e),parent=w)
    def backlog():
        items=db.execute('SELECT id,day,problem,metric,state FROM opportunities ORDER BY id DESC').fetchall()
        show("EXPERIMENTS  /  Private hypotheses across all dates\n\n"+('\n\n'.join(f'#{i}   {state}   /   {d}\n{p}\nTest: {m}' for i,d,p,m,state in items) or 'Select one entry and choose Add hypothesis.'))
    def add():
        if len(selected())!=1: return show('Select exactly one entry to turn into a hypothesis.')
        p=simpledialog.askstring("Private hypothesis","Describe the possible problem without confidential details.",initialvalue=selected()[0][2],parent=w)
        if not p:return
        m=simpledialog.askstring("Evidence","What would you measure on synthetic cases?",parent=w)
        if not m:return
        if secret.search(p+' '+m):return show("Remove possible credentials first.")
        try: promote(db,day.get(),p,m)
        except ValueError as e:return show(str(e))
        backlog()
    def change():
        backlog()
        i=simpledialog.askinteger("Change stage","Opportunity number",parent=w)
        if i is None:return
        state=simpledialog.askstring("Change stage","Proposed, Testing, Reviewed or Parked",parent=w)
        if not state:return
        state=state.strip().title()
        if state not in ('Proposed','Testing','Reviewed','Parked'):return show("Unknown stage. No change.")
        with db:
            if not db.execute("UPDATE opportunities SET state=? WHERE id=?",(state,i)).rowcount:return show("Unknown number.")
        backlog()
    for title,fn in [('Refresh',load),('Export Word',export),('LinkedIn ideas',lambda:show(ideas(rows))),('Add hypothesis',add),('Experiment backlog',backlog),('Change stage',change)]:
        ttk.Button(buttons,text=title,command=fn).pack(side='left',padx=3)
    day.bind('<<ComboboxSelected>>',load)
    box.bind('<<ListboxSelect>>',preview)
    load()
    return w
