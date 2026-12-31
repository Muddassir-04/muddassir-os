"""Offline, aggregate-only activity panels. Never read prompt or note text."""
import tkinter as tk
from datetime import timedelta
from tkinter.scrolledtext import ScrolledText

BG = "#0e1420"
PANEL = "#182334"
INK = "#f1f6ff"
MUTED = "#acbdd4"
TEAL = "#74e3c1"
BLUE = "#98bafe"
PROVIDERS = ("ChatGPT", "Claude", "Gemini", "Grok")


def activity(db, day):
    start = day - timedelta(days=29)
    dates = [(start + timedelta(days=i)).isoformat() for i in range(30)]
    bounds = dates[0], dates[-1]
    notes = dict(db.execute("""SELECT stamp,count(*) FROM notes
        WHERE kind='learned' AND stamp BETWEEN ? AND ? GROUP BY stamp""", bounds))
    # One event can have many tags. Count the event exactly once.
    events = dict(db.execute("""SELECT provider,count(*) FROM signals
        WHERE seen BETWEEN ? AND ? GROUP BY provider""", bounds))
    return [notes.get(d, 0) for d in dates], {p:events.get(p, 0) for p in PROVIDERS}


def button(parent, text, command, primary=False):
    return tk.Button(parent, text=text, command=command, relief="flat", bd=0,
                     bg=TEAL if primary else PANEL, fg=BG if primary else INK,
                     activebackground=BLUE, activeforeground=BG, cursor="hand2",
                     font=("Segoe UI",10,"bold"), padx=9, pady=6,
                     highlightthickness=1, highlightbackground=BG, highlightcolor=TEAL)


def label(parent, text, size=10, color=MUTED):
    return tk.Label(parent, text=text, bg=parent.cget("bg"), fg=color,
                    font=("Segoe UI",size,"bold"), anchor="w")


def editor(parent, height):
    return ScrolledText(parent, height=height, width=1, wrap="word", bg=PANEL,
                        fg=INK, insertbackground=TEAL, selectbackground="#345685",
                        font=("Segoe UI",11), relief="flat", bd=0, padx=14, pady=10)


def nav_button(nav,text,fn,primary=False):
    if text in ("Experiment lab","Memory"):
        label(nav,"CREATE" if text=="Experiment lab" else "REVIEW",8,BLUE).pack(anchor="w",pady=(6,2))
    item=button(nav,text,fn,primary)
    item.configure(anchor="w",pady=3,padx=12,width=17)
    item.pack(fill="x",pady=1)


def shell(app, db, today):
    app.geometry(f"{min(1140,app.winfo_screenwidth()-50)}x{min(740,app.winfo_screenheight()-95)}")
    app.minsize(780,510)
    app.configure(bg=BG)
    nav=tk.Frame(app,bg=BG)
    nav.pack(side="left",fill="y",padx=(14,6),pady=16)
    label(nav,"Muddassir OS",15,TEAL).pack(anchor="w",pady=(0,4))
    label(nav,"WORKSPACE",8,BLUE).pack(anchor="w",pady=(0,3))
    main=tk.Frame(app,bg=BG)
    main.pack(side="left",fill="both",expand=True,padx=12,pady=14)
    aside=tk.Frame(app,width=248,bg=PANEL)
    aside.pack_propagate(False)
    label(aside,"Last 30 days",14,INK).pack(fill="x",padx=16,pady=(18,2))
    label(aside,"India time  /  includes today",9).pack(fill="x",padx=16)
    chart=tk.Canvas(aside,bg=PANEL,highlightthickness=0)
    chart.pack(fill="both",expand=True,padx=16,pady=8)
    button(aside,"Refresh activity",lambda:refresh()).pack(fill="x",padx=10,pady=10)

    def arrange(event):
        if event.widget is not app:
            return
        if event.width>=1030 and not aside.winfo_manager():
            aside.pack(side="right",fill="y",before=main,pady=16,padx=(4,14))
        elif event.width<1030 and aside.winfo_manager():
            aside.pack_forget()
    app.bind("<Configure>",arrange,add="+")

    def refresh():
        counts,events=activity(db,today())
        chart.delete("all")
        def line(x,y,text,color=INK,sz=10,anchor="w"):
            chart.create_text(x,y,text=text,anchor=anchor,fill=color,font=("Segoe UI",sz,"bold"))
        line(0,24,"Learning notes",TEAL)
        line(0,57,str(sum(counts)),INK,22)
        line(210,57,f"{sum(n>0 for n in counts)} active days",MUTED,9,"e")
        peak=max(counts) or 1
        for i,n in enumerate(counts):
            chart.create_rectangle(i*7,144-max(2,60*n/peak),i*7+5,144,
                                   fill=TEAL if n else "#374965",outline="")
        line(0,162,"29 days ago",MUTED,9)
        line(210,162,"Today",MUTED,9,"e")
        line(0,206,"Chat events",BLUE)
        scale=max(events.values()) or 1
        for index,(provider,n) in enumerate(events.items()):
            y=240+index*37
            line(0,y,provider)
            line(210,y,str(n),INK,10,"e")
            chart.create_rectangle(0,y+12,210,y+16,fill="#374965",outline="")
            if n:
                chart.create_rectangle(0,y+12,210*n/scale,y+16,fill=BLUE,outline="")
        line(0,400,"By capture date, not skill level.",MUTED,9)
        app.activity_summary=("Last 30 days   /   India time\n\n"
            f"{sum(counts)} learning notes on {sum(n>0 for n in counts)} days\n\n"
            "Captured events by assistant\n"+"\n".join(f"{p}   {v}" for p,v in events.items())+
            "\n\nOne event may have multiple topics. Dates show capture time. "
            "These counts do not measure proficiency.")
        if 1 < chart.winfo_height() < 420:
            chart.scale("all",0,0,1,(chart.winfo_height()-12)/420)
    chart.bind("<Configure>",lambda event:refresh())
    app.refresh_activity=refresh
    refresh()
    return nav, main
