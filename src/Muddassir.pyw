import os
import sys
sys.dont_write_bytecode=True
os.environ["MOS_DESKTOP_LAB"]="1"
os.environ["MUDDASSIR_PROFILE"]="lab"
os.environ["MUDDASSIR_OFFLINE_AI"]="0"
import privacy
"""Double-click launcher. Keep the data path identical to desk.py."""
import desk
from contextlib import closing
from tkinter import messagebox

if __name__ == "__main__":
    try:
        with closing(desk.connect(privacy.database(create=True))) as db:
            desk.gui(db).mainloop()
    except Exception as exc:
        messagebox.showerror("Muddassir OS", "Could not start. Check the folder and Python installation. " + type(exc).__name__)
