"""Default to a separate local lab. No implicit migration."""
from pathlib import Path
import os
import re
import stat

BLOCK = re.compile(r"(?i)\b(?:e-?mails?|smtp|imap|inbox|corporate|employer|workplace|proprietary|restricted|organization|organisation)\b|password|api[ _-]?key|access[ _-]?code|token|credential|secret|bearer|private[ _-]?key|sk-|@|https?://|outlook|mailbox|gmail|companyonly|staffonly|customer|confidential|internal|\d{9,}")


def local_path(path):
    path = Path(path)
    if not path.is_absolute() or str(path).startswith(("\\\\","//")):
        raise ValueError("Use an absolute local path.")
    if any(part.lower().startswith(("onedrive","dropbox","google drive")) or part==".." for part in path.parts):
        raise ValueError("Choose a non-synced path.")
    for item in [*path.parents,path]:
        try:
            info=item.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info,"st_file_attributes",0)&1024:
            raise ValueError("Links and reparse points are not supported.")
    return path


def storage_root():
    if os.environ.get("MOS_DESKTOP_LAB")=="1":
        return Path(__file__).resolve().parent.parent.parent/"Muddassir-Public-Demo"
    return Path(os.environ["LOCALAPPDATA"])/"Muddassir-Public-CLI"


def database(create=False):
    profile=os.environ.get("MUDDASSIR_PROFILE","lab")
    if profile not in ("lab","personal"):
        raise ValueError("Invalid data profile")
    path=local_path(storage_root()/profile/"private.sqlite3")
    for suffix in ("-wal","-shm","-journal"):
        local_path(str(path)+suffix)
    if create:
        path.parent.mkdir(parents=True,exist_ok=True)
    return path


def approve(parent,content):
    from tkinter import messagebox
    if os.environ.get("MUDDASSIR_OFFLINE_AI")!="1":
        messagebox.showinfo("Models disabled","Offline model processing is disabled by default.",parent=parent)
        return False
    if BLOCK.search(content) or len(content)>2400:
        messagebox.showwarning("Private input","Remove restricted content or shorten the selection.",parent=parent)
        return False
    return messagebox.askyesno("Confirm local inference","Only proceed with a trusted offline service on 127.0.0.1:11434. Review the input below.\n\n"+content,parent=parent,default="no")
