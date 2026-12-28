"""Only for an explicitly staged, closed SQLite copy. Never replaces a file."""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3
import chief
import privacy

CORE=("notes","interests","signals","opportunities")


def audit(db):
    if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
        raise ValueError("Integrity check failed.")
    available={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "notes" not in available:
        raise ValueError("Expected a desk database.")
    return {t:db.execute("SELECT count(*) FROM "+t).fetchone()[0] for t in CORE if t in available}


def rehearse(folder):
    folder=privacy.local_path(folder)
    src=privacy.local_path(folder/"staged.sqlite3")
    if not src.is_file() or list(folder.glob("staged.sqlite3-*")):
        raise ValueError("Stage a closed, standalone database without sidecars.")
    dest=folder/"rehearsal"
    dest.mkdir(exist_ok=False)
    backup=dest/"backup.sqlite3"
    trial=dest/"trial.sqlite3"
    with closing(sqlite3.connect(src.as_uri()+"?mode=ro&immutable=1",uri=True)) as original:
        counts=audit(original)
        with closing(sqlite3.connect(backup)) as safe:
            original.backup(safe)
            if audit(safe)!=counts:
                raise ValueError("Backup counts differ.")
            with closing(sqlite3.connect(trial)) as candidate:
                safe.backup(candidate)
                chief.setup(candidate)
                with candidate:
                    candidate.execute("CREATE TABLE IF NOT EXISTS os_options(name TEXT PRIMARY KEY)")
                after=audit(candidate)
                if any(after.get(t)!=n for t,n in counts.items()):
                    raise ValueError("Migration counts differ.")
    return counts


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--staged-folder",required=True,type=Path)
    args=parser.parse_args()
    print("Verified original table counts",rehearse(args.staged_folder))
