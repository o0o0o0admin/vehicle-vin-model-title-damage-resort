import sys, os, subprocess, importlib.util
VENV = os.path.abspath(os.path.join(os.path.dirname(__file__), ".venv"))
if sys.prefix != VENV and not (hasattr(sys,'real_prefix') or (hasattr(sys,'base_prefix') and sys.base_prefix!=sys.prefix)):
    os.system(f'"{sys.executable}" -m venv "{VENV}"')
    exe = os.path.join(VENV, "Scripts" if os.name=="nt" else "bin", "python")
    os.execl(exe, exe, *sys.argv)

REQUIRED = ["pandas==2.2.2"]
def _install():
    for p in REQUIRED:
        name = p.split("==")[0].split(">")[0].split("<")[0]
        if importlib.util.find_spec(name) is None:
            subprocess.check_call([sys.executable, "-m", "pip", "install", p, "--quiet"])
_install()

import tkinter as tk
from tkinter import ttk, scrolledtext
import queue, threading, glob, time, math, csv

class SafeGUI:
    def __init__(self, master):
        self.master = master
        master.title("CSV Merger – VIN & More")
        self.txt = scrolledtext.ScrolledText(master, width=90, height=25)
        self.txt.pack(fill="both", expand=True)
        self.lbl = ttk.Label(master, text="Estimated time remaining: --")
        self.lbl.pack(pady=4)
        self.q = queue.Queue()
        self.after = master.after
        self.periodic()

    def log(self, msg):
        self.q.put(msg)

    def periodic(self):
        try:
            while True:
                msg = self.q.get_nowait()
                self.txt.insert("end", msg + "\n")
                self.txt.see("end")
        except queue.Empty:
            pass
        self.after(100, self.periodic)

    def set_eta(self, eta_str):
        self.lbl.config(text=eta_str)

def clean_value(v):
    if v is None: return ""
    return str(v).replace("\r", " ").replace("\n", " ").strip()

def merge_csv_files(root_dir, gui):
    start = time.time()
    csv_files = sorted(glob.glob(os.path.join(root_dir, "*.csv")))
    if not csv_files:
        gui.log("No CSV files found in ./")
        return
    target = os.path.join(root_dir, "merged.csv")
    gui.log(f"Found {len(csv_files)} file(s). Target: {target}")

    total_rows = 0
    cols = ["VIN", "VEHICLE", "TITLE", "LOCATION", "DAMAGE"]

    with open(target, "w", newline='', encoding="utf-8") as out_f:
        writer = csv.writer(out_f)
        writer.writerow(cols)
        for idx, fp in enumerate(csv_files, 1):
            gui.log(f"[{idx}/{len(csv_files)}] Processing {os.path.basename(fp)}")
            try:
                with open(fp, newline='', encoding="utf-8") as f_in:
                    reader = csv.DictReader(f_in)
                    for row in reader:
                        vals = [clean_value(row.get(c, "")) for c in cols]
                        writer.writerow(vals)
                        total_rows += 1
            except Exception as e:
                gui.log(f"Error reading {fp}: {e}")
                continue
            # basic ETA
            elapsed = time.time() - start
            files_done = idx
            files_left = len(csv_files) - idx
            if files_done > 0:
                sec_per = elapsed / files_done
                eta = sec_per * files_left
                mins, secs = divmod(eta, 60)
                gui.set_eta(f"ETA: {int(mins)}m {int(secs)}s")
    gui.log(f"Completed. {total_rows} rows written to merged.csv")
    gui.set_eta("Finished")

if __name__ == "__main__":
    root = tk.Tk()
    gui = SafeGUI(root)
    t = threading.Thread(target=merge_csv_files, args=(os.getcwd(), gui), daemon=True)
    t.start()
    root.mainloop()