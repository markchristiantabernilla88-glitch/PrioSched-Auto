"""
PT 101 - Platform Technologies | Final Project - Topic 1
CPU Scheduling Simulator: FCFS, non-preemptive SJF, preemptive SRTF, Priority

Run:  python cpu_scheduler.py        (Python 3.8+, standard library only)

Formulas
    CT  = completion time
    TAT = CT - AT
    WT  = TAT - BT
    RT  = first start time - AT
Priority convention: a SMALLER number means a HIGHER priority.
"""

import csv
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

# ----------------------------------------------------------------------------
# SCHEDULING ENGINE (no GUI code, so it can be tested on its own)
# ----------------------------------------------------------------------------

ALGORITHMS = {
    "FCFS": "First-Come, First-Served (non-preemptive)",
    "SJF": "Shortest Job First (non-preemptive)",
    "SRTF": "Shortest Remaining Time First (preemptive)",
    "Priority": "Priority Scheduling",
}


def validate(rows):
    """rows: list of (pid, at, bt, priority). Returns list of dicts or raises ValueError."""
    if not rows:
        raise ValueError("Add at least one process.")
    procs, seen = [], set()
    for idx, (pid, at, bt, pr) in enumerate(rows):
        pid = str(pid).strip()
        if not pid:
            raise ValueError(f"Row {idx + 1}: Process ID is empty.")
        if pid in seen:
            raise ValueError(f"Duplicate Process ID: {pid}")
        seen.add(pid)
        try:
            at, bt, pr = int(at), int(bt), int(pr)
        except (TypeError, ValueError):
            raise ValueError(f"{pid}: Arrival, Burst and Priority must be whole numbers.")
        if at < 0:
            raise ValueError(f"{pid}: Arrival time cannot be negative.")
        if bt <= 0:
            raise ValueError(f"{pid}: Burst time must be greater than 0.")
        if pr < 0:
            raise ValueError(f"{pid}: Priority cannot be negative.")
        procs.append({"pid": pid, "at": at, "bt": bt, "pr": pr, "order": idx})
    return procs


def simulate(procs, algo, priority_preemptive=False, tie="Arrival Time"):
    """
    Simulate one algorithm one time unit at a time.
    Returns dict: segments [(start, end, pid|None)], results {pid: {...}}, avg, trace [str].
    tie: "Arrival Time" (earlier arrival wins) or "Process ID" (input order wins).
    """
    preemptive = algo == "SRTF" or (algo == "Priority" and priority_preemptive)
    rem = {p["pid"]: p["bt"] for p in procs}
    by_id = {p["pid"]: p for p in procs}
    first_start, completion = {}, {}

    def primary(p):
        if algo == "FCFS":
            return p["at"]
        if algo == "SJF":
            return p["bt"]
        if algo == "SRTF":
            return rem[p["pid"]]
        return p["pr"]  # Priority

    def key(p):
        second = p["at"] if tie == "Arrival Time" else p["order"]
        return (primary(p), second, p["order"])

    def fmt(p):
        label = {"FCFS": "AT", "SJF": "BT", "SRTF": "RemBT", "Priority": "Pri"}[algo]
        return f"{p['pid']}({label}={primary(p)})"

    t, done, current = 0, 0, None
    units, trace = [], []
    last_logged = "__start__"

    while done < len(procs):
        ready = [p for p in procs if p["at"] <= t and rem[p["pid"]] > 0]
        if not ready:
            chosen = None
        elif current is not None and rem[current] > 0 and not preemptive:
            chosen = current                      # non-preemptive: keep running
        else:
            best = min(ready, key=key)
            cur = by_id.get(current) if current else None
            # preemptive: do not switch on a pure tie, keep the running process
            if preemptive and cur and rem[current] > 0 and primary(cur) == primary(best):
                best = cur
            chosen = best["pid"]

        if chosen != last_logged:
            if chosen is None:
                trace.append(f"t={t}: no process has arrived -> CPU IDLE")
            else:
                rq = ", ".join(fmt(p) for p in sorted(ready, key=key))
                why = "(preempted/new pick)" if preemptive and current else ""
                trace.append(f"t={t}: ready queue [{rq}] -> run {chosen} {why}".rstrip())
            last_logged = chosen

        current = chosen
        if chosen is not None:
            first_start.setdefault(chosen, t)
            rem[chosen] -= 1
        units.append(chosen)
        t += 1
        if chosen is not None and rem[chosen] == 0:
            completion[chosen] = t
            done += 1
            trace.append(f"t={t}: {chosen} finished (CT={t})")
            current = None

    # merge unit slots into Gantt segments
    segments = []
    for i, pid in enumerate(units):
        if segments and segments[-1][2] == pid:
            segments[-1] = (segments[-1][0], i + 1, pid)
        else:
            segments.append((i, i + 1, pid))

    results = {}
    for p in procs:
        ct = completion[p["pid"]]
        tat = ct - p["at"]
        wt = tat - p["bt"]
        rt = first_start[p["pid"]] - p["at"]
        results[p["pid"]] = {"at": p["at"], "bt": p["bt"], "pr": p["pr"],
                             "ct": ct, "tat": tat, "wt": wt, "rt": rt}
    n = len(procs)
    avg = {k: sum(r[k] for r in results.values()) / n for k in ("tat", "wt", "rt")}
    return {"segments": segments, "results": results, "avg": avg, "trace": trace}


def algo_title(algo, priority_preemptive):
    if algo == "Priority":
        return "Priority Scheduling (" + ("Preemptive" if priority_preemptive else "Non-Preemptive") + ")"
    return ALGORITHMS[algo]


def comparison_text(all_results):
    """all_results: {name: sim dict}. Returns a short comparison paragraph."""
    lines = []
    for key, label in (("wt", "waiting time"), ("tat", "turnaround time"), ("rt", "response time")):
        low = min(r["avg"][key] for r in all_results.values())
        winners = [n for n, r in all_results.items() if abs(r["avg"][key] - low) < 1e-9]
        lines.append(f"\u2022 Lowest average {label}: {', '.join(winners)} ({low:.2f})")
    lines.append("")
    lines.append("SJF and SRTF usually give the lowest waiting time but can starve long processes. "
                 "FCFS is simple and fair by arrival order but suffers from the convoy effect. "
                 "Priority favors important processes, but low-priority ones may starve.")
    return "\n".join(lines)


# ----------------------------------------------------------------------------
# GUI  (dark, card-style layout)
# ----------------------------------------------------------------------------

F = "Segoe UI"
BG, CARD, CARD_ALT = "#0a0a0a", "#141414", "#1b1b1b"
ROW_A, ROW_B = "#0b0b0b", "#1c1c1c"
BORDER, INPUT = "#2b2b2b", "#1c1c1c"
FG, MUTED, LIGHT, DANGER = "#fafafa", "#a1a1a1", "#e5e5e5", "#ef4444"

PALETTE = ["#60a5fa", "#34d399", "#fbbf24", "#f87171", "#a78bfa", "#f472b6",
           "#22d3ee", "#a3e635", "#fb923c", "#2dd4bf", "#e879f9", "#facc15"]
IDLE_COLOR = "#3a3a3a"

SAMPLE = [("P1", 0, 5, 2), ("P2", 1, 3, 1), ("P3", 2, 8, 3), ("P4", 3, 6, 1), ("P5", 4, 2, 2)]


class FlatButton(tk.Label):
    """Label-based button so colors look the same on Windows, macOS and Linux."""

    def __init__(self, parent, text, command, primary=False, danger=False, padx=14, pady=7, bg=None):
        self.normal = LIGHT if primary else (bg or CARD)
        self.hover = "#ffffff" if primary else "#262626"
        fg = "#0a0a0a" if primary else (DANGER if danger else FG)
        super().__init__(parent, text=text, bg=self.normal, fg=fg, cursor="hand2",
                         padx=padx, pady=pady, font=(F, 10, "bold" if primary else "normal"),
                         highlightthickness=1, highlightbackground=LIGHT if primary else BORDER)
        self.command = command
        self.bind("<Enter>", lambda e: self.configure(bg=self.hover))
        self.bind("<Leave>", lambda e: self.configure(bg=self.normal))
        self.bind("<Button-1>", lambda e: self.command())


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CPU Scheduling Simulator - PT101 Final Project")
        self.geometry("1150x820")
        self.minsize(980, 640)
        self.configure(bg=BG)
        self.procs = []          # list of (pid, at, bt, pr)
        self.editing = None      # pid being edited
        self.colors = {}
        self._style()
        self._scroll_page()
        self._process_section()
        self._settings_section()
        self._results_section()
        self.load_sample()

    # ------------------------------------------------------------ styling / helpers
    def _style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("Dark.Treeview", background=ROW_A, fieldbackground=ROW_A, foreground=FG,
                    rowheight=30, borderwidth=0, font=(F, 10))
        s.configure("Dark.Treeview.Heading", background=CARD_ALT, foreground=FG, relief="flat",
                    font=(F, 10, "bold"), padding=(8, 8), borderwidth=0)
        s.map("Dark.Treeview.Heading", background=[("active", CARD_ALT)])
        s.map("Dark.Treeview", background=[("selected", "#2a2a2a")], foreground=[("selected", FG)])
        s.layout("Dark.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        s.configure("Dark.TCombobox", fieldbackground=INPUT, background=INPUT, foreground=FG,
                    arrowcolor=FG, bordercolor=BORDER, lightcolor=INPUT, darkcolor=INPUT,
                    selectbackground=INPUT, selectforeground=FG, padding=5)
        s.map("Dark.TCombobox", fieldbackground=[("readonly", INPUT)], foreground=[("readonly", FG)],
              selectbackground=[("readonly", INPUT)], selectforeground=[("readonly", FG)])
        s.configure("Vertical.TScrollbar", background="#2a2a2a", troughcolor=BG, bordercolor=BG,
                    arrowcolor=FG, lightcolor="#2a2a2a", darkcolor="#2a2a2a")
        s.configure("Horizontal.TScrollbar", background="#2a2a2a", troughcolor=CARD, bordercolor=CARD,
                    arrowcolor=FG, lightcolor="#2a2a2a", darkcolor="#2a2a2a")
        self.option_add("*TCombobox*Listbox.background", INPUT)
        self.option_add("*TCombobox*Listbox.foreground", FG)
        self.option_add("*TCombobox*Listbox.selectBackground", "#333333")
        self.option_add("*TCombobox*Listbox.selectForeground", FG)

    def _card(self, parent):
        return tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)

    def _entry(self, parent, var, readonly=False):
        return tk.Entry(parent, textvariable=var, bg=INPUT, fg=MUTED if readonly else FG,
                        insertbackground=FG, relief="flat", font=(F, 10),
                        state="readonly" if readonly else "normal", readonlybackground=INPUT,
                        highlightthickness=1, highlightbackground=BORDER, highlightcolor="#707070")

    def _combo(self, parent, var, values, width=26):
        return ttk.Combobox(parent, textvariable=var, values=values, state="readonly",
                            style="Dark.TCombobox", width=width, font=(F, 10))

    def _scroll_page(self):
        outer = tk.Frame(self, bg=BG)
        outer.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(outer, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(outer, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.page = tk.Frame(self.canvas, bg=BG)
        self._win = self.canvas.create_window((0, 0), window=self.page, anchor="nw")
        self.page.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._win, width=e.width))
        self.bind_all("<MouseWheel>", self._wheel)
        self.bind_all("<Button-4>", lambda e: self._wheel(e, -1))
        self.bind_all("<Button-5>", lambda e: self._wheel(e, 1))

    def _wheel(self, e, direction=None):
        if isinstance(e.widget, tk.Text):
            return
        if direction is None:
            direction = -1 if e.delta > 0 else 1
        self.canvas.yview_scroll(direction * 3, "units")

    # ------------------------------------------------------------ process management
    def _process_section(self):
        sec = tk.Frame(self.page, bg=BG)
        sec.pack(fill="x", padx=24, pady=(20, 0))

        tk.Label(sec, text="CPU Scheduling", font=(F, 20, "bold"), bg=BG, fg=FG).pack(anchor="w")
        tk.Label(sec, text="FCFS  \u2022  SJF  \u2022  SRTF  \u2022  Priority Scheduling Simulator",
                 font=(F, 10), bg=BG, fg=MUTED).pack(anchor="w")
        tk.Frame(sec, bg=BORDER, height=1).pack(fill="x", pady=(14, 18))

        hdr = tk.Frame(sec, bg=BG)
        hdr.pack(fill="x")
        left = tk.Frame(hdr, bg=BG)
        left.pack(side="left")
        tk.Label(left, text="Process Management", font=(F, 13, "bold"), bg=BG, fg=FG).pack(anchor="w")
        tk.Label(left, text="Add, edit, or remove processes from the scheduling queue",
                 font=(F, 9), bg=BG, fg=MUTED).pack(anchor="w")
        btns = tk.Frame(hdr, bg=BG)
        btns.pack(side="right")
        for text, cmd in (("\u25A4  Load Sample", self.load_sample), ("\u2193  Export", self.export_csv),
                          ("\u2191  Import", self.import_csv), ("\u2715  Clear All", self.clear_all)):
            FlatButton(btns, text, cmd, bg=BG).pack(side="left", padx=3)

        # add / edit card
        card = self._card(sec)
        card.pack(fill="x", pady=(14, 0))
        title_row = tk.Frame(card, bg=CARD)
        title_row.pack(fill="x", padx=16, pady=(14, 8))
        self.form_title = tk.Label(title_row, text="Add New Process", font=(F, 11, "bold"), bg=CARD, fg=FG)
        self.form_title.pack(side="left")
        self.cancel_btn = FlatButton(title_row, "Cancel", self._end_edit, padx=10, pady=3)

        grid = tk.Frame(card, bg=CARD)
        grid.pack(fill="x", padx=16, pady=(0, 16))
        for c in range(5):
            grid.columnconfigure(c, weight=1, uniform="f")
        self.v_id, self.v_at, self.v_bt, self.v_pr = (tk.StringVar() for _ in range(4))
        fields = (("Process ID", self.v_id, True), ("Arrival Time", self.v_at, False),
                  ("Burst Time", self.v_bt, False), ("Priority", self.v_pr, False))
        for c, (label, var, ro) in enumerate(fields):
            tk.Label(grid, text=label, font=(F, 9, "bold"), bg=CARD, fg=FG).grid(row=0, column=c, sticky="w", padx=(0, 12))
            self._entry(grid, var, ro).grid(row=1, column=c, sticky="ew", padx=(0, 12), ipady=7, pady=(4, 0))
        self.submit_btn = FlatButton(grid, "+  Add Process", self.submit, primary=True, pady=8)
        self.submit_btn.grid(row=1, column=4, sticky="ew", pady=(4, 0))

        # table
        self.count_lbl = tk.Label(sec, text="", font=(F, 11, "bold"), bg=BG, fg=FG)
        self.count_lbl.pack(anchor="w", pady=(18, 8))
        self.table = self._card(sec)
        self.table.pack(fill="x")

    def _next_id(self):
        used = {p[0] for p in self.procs}
        n = 1
        while f"P{n}" in used:
            n += 1
        return f"P{n}"

    def _reset_form(self):
        self.v_id.set(self._next_id())
        self.v_at.set("0")
        self.v_bt.set("1")
        self.v_pr.set("1")

    def _refresh_table(self):
        for w in self.table.winfo_children():
            w.destroy()
        self.count_lbl.configure(text=f"Current Processes ({len(self.procs)})")
        heads = ("Process ID", "Arrival Time", "Burst Time", "Priority", "Actions")

        def make_row(bg):
            row = tk.Frame(self.table, bg=bg)
            row.pack(fill="x")
            for c in range(5):
                row.columnconfigure(c, weight=1, uniform="t")
            return row

        hr = make_row(CARD_ALT)
        for c, h in enumerate(heads):
            tk.Label(hr, text=h, font=(F, 10, "bold"), bg=CARD_ALT, fg=FG, anchor="w").grid(
                row=0, column=c, sticky="ew", padx=12, pady=11)

        if not self.procs:
            tk.Label(self.table, text="No processes yet. Add one above or load a sample.",
                     bg=ROW_A, fg=MUTED, font=(F, 10), pady=22).pack(fill="x")
            return

        for i, (pid, at, bt, pr) in enumerate(self.procs):
            bg = ROW_A if i % 2 == 0 else ROW_B
            row = make_row(bg)
            for c, val in enumerate((pid, at, bt, pr)):
                tk.Label(row, text=str(val), font=(F, 10, "bold" if c == 0 else "normal"),
                         bg=bg, fg=FG, anchor="w").grid(row=0, column=c, sticky="ew", padx=12, pady=11)
            act = tk.Frame(row, bg=bg)
            act.grid(row=0, column=4, sticky="w", padx=12)
            FlatButton(act, "\u270E", lambda p=pid: self._start_edit(p), padx=8, pady=2, bg=bg).pack(side="left", padx=(0, 6))
            FlatButton(act, "\u2715", lambda p=pid: self._delete(p), danger=True, padx=8, pady=2, bg=bg).pack(side="left")

    def submit(self):
        pid = self.v_id.get().strip()
        at, bt, pr = self.v_at.get().strip(), self.v_bt.get().strip(), self.v_pr.get().strip() or "0"
        others = [p for p in self.procs if p[0] != self.editing]
        try:
            validate(others + [(pid, at, bt, pr)])
        except ValueError as e:
            messagebox.showerror("Invalid input", str(e))
            return
        new = (pid, int(at), int(bt), int(pr))
        if self.editing is not None:
            idx = next(i for i, p in enumerate(self.procs) if p[0] == self.editing)
            self.procs[idx] = new
        else:
            self.procs.append(new)
        self._end_edit()

    def _start_edit(self, pid):
        p = next(p for p in self.procs if p[0] == pid)
        self.editing = pid
        self.v_id.set(p[0])
        self.v_at.set(p[1])
        self.v_bt.set(p[2])
        self.v_pr.set(p[3])
        self.form_title.configure(text=f"Edit Process ({pid})")
        self.submit_btn.configure(text="Save Changes")
        self.cancel_btn.pack(side="right")

    def _end_edit(self):
        self.editing = None
        self.form_title.configure(text="Add New Process")
        self.submit_btn.configure(text="+  Add Process")
        self.cancel_btn.pack_forget()
        self._reset_form()
        self._refresh_table()

    def _delete(self, pid):
        self.procs = [p for p in self.procs if p[0] != pid]
        self._end_edit()

    def clear_all(self):
        self.procs = []
        self._end_edit()

    def load_sample(self):
        self.procs = list(SAMPLE)
        self._end_edit()

    def export_csv(self):
        if not self.procs:
            messagebox.showinfo("Export", "There are no processes to export.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")],
                                            initialfile="processes.csv")
        if not path:
            return
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["Process ID", "Arrival Time", "Burst Time", "Priority"])
            w.writerows(self.procs)
        self.status.set(f"Exported {len(self.procs)} processes to {path}")

    def import_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
        if not path:
            return
        try:
            with open(path, newline="") as f:
                rows = [r for r in csv.reader(f) if any(c.strip() for c in r)]
            if rows and not rows[0][1].strip().lstrip("-").isdigit():
                rows = rows[1:]                      # skip header row
            rows = [(r[0].strip(), r[1].strip(), r[2].strip(), (r[3].strip() if len(r) > 3 and r[3].strip() else "0"))
                    for r in rows]
            validate(rows)
        except (ValueError, IndexError, OSError) as e:
            messagebox.showerror("Import failed",
                                 f"{e}\n\nExpected columns: Process ID, Arrival Time, Burst Time, Priority")
            return
        self.procs = [(p, int(a), int(b), int(c)) for p, a, b, c in rows]
        self._end_edit()
        self.status.set(f"Imported {len(self.procs)} processes from {path}")

    # ------------------------------------------------------------ simulation settings
    def _settings_section(self):
        sec = tk.Frame(self.page, bg=BG)
        sec.pack(fill="x", padx=24, pady=(22, 0))
        tk.Label(sec, text="Simulation Settings", font=(F, 13, "bold"), bg=BG, fg=FG).pack(anchor="w")
        tk.Label(sec, text="Choose an algorithm, then run the simulation", font=(F, 9), bg=BG, fg=MUTED).pack(anchor="w")

        card = self._card(sec)
        card.pack(fill="x", pady=(14, 0))
        grid = tk.Frame(card, bg=CARD)
        grid.pack(fill="x", padx=16, pady=16)
        for c in range(4):
            grid.columnconfigure(c, weight=1, uniform="s")
        self.algo_var = tk.StringVar(value="FCFS")
        self.pmode_var = tk.StringVar(value="Non-Preemptive")
        self.tie_var = tk.StringVar(value="Arrival Time")
        items = (("Algorithm", self.algo_var, ["FCFS", "SJF", "SRTF", "Priority", "Compare All"]),
                 ("Priority Mode", self.pmode_var, ["Non-Preemptive", "Preemptive"]),
                 ("Tie-Breaking Rule", self.tie_var, ["Arrival Time", "Process ID"]))
        for c, (label, var, vals) in enumerate(items):
            tk.Label(grid, text=label, font=(F, 9, "bold"), bg=CARD, fg=FG).grid(row=0, column=c, sticky="w")
            self._combo(grid, var, vals, width=10).grid(row=1, column=c, sticky="ew", padx=(0, 12), pady=(4, 0))
        FlatButton(grid, "\u25B6  Run Simulation", self.run, primary=True, pady=8).grid(
            row=1, column=3, sticky="ew", pady=(4, 0))
        tk.Label(card, text="Lower priority number = higher priority", font=(F, 8), bg=CARD,
                 fg=MUTED).pack(anchor="w", padx=16, pady=(0, 12))

    # ------------------------------------------------------------ results
    def _results_section(self):
        sec = tk.Frame(self.page, bg=BG)
        sec.pack(fill="x", padx=24, pady=(22, 24))
        self.results_head = tk.Label(sec, text="Results", font=(F, 13, "bold"), bg=BG, fg=FG)
        self.results_head.pack(anchor="w")

        tabs = tk.Frame(sec, bg=BG)
        tabs.pack(anchor="w", pady=(10, 12))
        self.tab_btns = {}
        for name, label in (("results", "Gantt & Metrics"), ("trace", "Step-by-Step Trace"), ("cmp", "Comparison")):
            b = tk.Label(tabs, text=label, font=(F, 10, "bold"), padx=14, pady=6, cursor="hand2",
                         bg=BG, fg=MUTED, highlightthickness=1, highlightbackground=BORDER)
            b.pack(side="left", padx=(0, 4))
            b.bind("<Button-1>", lambda e, n=name: self._set_tab(n))
            self.tab_btns[name] = b

        body = tk.Frame(sec, bg=BG)
        body.pack(fill="x")
        self.frames = {n: tk.Frame(body, bg=BG) for n in ("results", "trace", "cmp")}

        tk.Label(self.frames["results"], text="Select an algorithm above and click Run Simulation.",
                 font=(F, 10), bg=CARD, fg=MUTED, pady=36, highlightbackground=BORDER,
                 highlightthickness=1).pack(fill="x")

        trace_wrap = tk.Frame(self.frames["trace"], bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        trace_wrap.pack(fill="x")
        self.trace_txt = tk.Text(trace_wrap, font=("Consolas", 10), bg=CARD, fg=FG, relief="flat",
                                 height=22, wrap="word", padx=12, pady=10, insertbackground=FG)
        ts = ttk.Scrollbar(trace_wrap, command=self.trace_txt.yview)
        self.trace_txt.configure(yscrollcommand=ts.set)
        ts.pack(side="right", fill="y")
        self.trace_txt.pack(fill="x")

        self._set_tab("results")
        self.status = tk.StringVar(value="Ready.")
        tk.Label(self, textvariable=self.status, anchor="w", bg="#101010", fg=MUTED,
                 font=(F, 9), padx=10, pady=4).pack(fill="x", side="bottom")

    def _set_tab(self, name):
        for n, f in self.frames.items():
            f.pack_forget()
            active = n == name
            self.tab_btns[n].configure(bg=CARD_ALT if active else BG, fg=FG if active else MUTED)
        self.frames[name].pack(fill="x")

    def run(self):
        try:
            procs = validate(self.procs)
        except ValueError as e:
            messagebox.showerror("Invalid input", str(e))
            return
        self.colors = {p["pid"]: PALETTE[i % len(PALETTE)] for i, p in enumerate(procs)}
        pre = self.pmode_var.get() == "Preemptive"
        tie = self.tie_var.get()
        choice = self.algo_var.get()
        algos = list(ALGORITHMS) if choice == "Compare All" else [choice]
        sims = {a: simulate(procs, a, pre, tie) for a in algos}

        for w in self.frames["results"].winfo_children():
            w.destroy()
        self.trace_txt.configure(state="normal")
        self.trace_txt.delete("1.0", "end")
        for a, s in sims.items():
            self._show_result(a, s, pre)
            self.trace_txt.insert("end", f"=== {algo_title(a, pre)} ===\n" + "\n".join(s["trace"]) + "\n\n")
        self.trace_txt.configure(state="disabled")

        all_sims = sims if choice == "Compare All" else {a: simulate(procs, a, pre, tie) for a in ALGORITHMS}
        self._show_comparison(all_sims, pre)
        self._set_tab("results")
        self.status.set(f"Simulation completed: {choice} | tie-break: {tie}")
        self.update_idletasks()
        total = max(self.page.winfo_height(), 1)
        offset = self.results_head.winfo_rooty() - self.page.winfo_rooty() - 10
        self.canvas.yview_moveto(max(offset, 0) / total)

    def _show_result(self, algo, sim, pre):
        card = self._card(self.frames["results"])
        card.pack(fill="x", pady=(0, 14))
        tk.Label(card, text=algo_title(algo, pre), font=(F, 12, "bold"), bg=CARD, fg=FG).pack(
            anchor="w", padx=16, pady=(14, 0))
        tk.Label(card, text="Gantt Chart / Timeline", font=(F, 9), bg=CARD, fg=MUTED).pack(
            anchor="w", padx=16, pady=(0, 6))
        self._gantt(card, sim["segments"])

        cols = ("pid", "at", "bt", "pr", "ct", "tat", "wt", "rt")
        heads = ("Process", "AT", "BT", "Priority", "CT", "TAT", "WT", "RT")
        tv = ttk.Treeview(card, columns=cols, show="headings", height=len(sim["results"]),
                          style="Dark.Treeview", selectmode="none")
        tv.tag_configure("odd", background=ROW_B)
        for c, h in zip(cols, heads):
            tv.heading(c, text=h)
            tv.column(c, width=80, anchor="center")
        for i, (pid, r) in enumerate(sim["results"].items()):
            tv.insert("", "end", tags=("odd",) if i % 2 else (),
                      values=(pid, r["at"], r["bt"], r["pr"], r["ct"], r["tat"], r["wt"], r["rt"]))
        tv.pack(fill="x", padx=16, pady=(4, 12))

        stats = tk.Frame(card, bg=CARD)
        stats.pack(fill="x", padx=16, pady=(0, 16))
        for c, (label, key) in enumerate((("Average TAT", "tat"), ("Average WT", "wt"), ("Average RT", "rt"))):
            stats.columnconfigure(c, weight=1, uniform="a")
            tile = tk.Frame(stats, bg=CARD_ALT, highlightbackground=BORDER, highlightthickness=1)
            tile.grid(row=0, column=c, sticky="ew", padx=(0, 10 if c < 2 else 0))
            tk.Label(tile, text=label, font=(F, 9), bg=CARD_ALT, fg=MUTED).pack(anchor="w", padx=12, pady=(8, 0))
            tk.Label(tile, text=f"{sim['avg'][key]:.2f}", font=(F, 16, "bold"), bg=CARD_ALT, fg=FG).pack(
                anchor="w", padx=12, pady=(0, 8))

    def _gantt(self, parent, segments):
        total = segments[-1][1]
        unit = max(18, min(48, 900 // max(total, 1)))
        top, left = 10, 16
        width = left * 2 + total * unit
        wrap = tk.Frame(parent, bg=CARD)
        wrap.pack(fill="x", padx=16, pady=(0, 8))
        cv = tk.Canvas(wrap, height=80, bg="#0f0f0f", highlightthickness=1, highlightbackground=BORDER,
                       scrollregion=(0, 0, width, 80))
        hs = ttk.Scrollbar(wrap, orient="horizontal", command=cv.xview)
        cv.configure(xscrollcommand=hs.set)
        cv.pack(fill="x")

        def toggle(e):
            if width > e.width:
                hs.pack(fill="x")
            else:
                hs.pack_forget()
        cv.bind("<Configure>", toggle)

        for s, e, pid in segments:
            x1, x2 = left + s * unit, left + e * unit
            cv.create_rectangle(x1, top, x2, top + 42, fill=self.colors.get(pid, IDLE_COLOR), outline="#0f0f0f", width=2)
            cv.create_text((x1 + x2) / 2, top + 21, text=pid if pid else "Idle",
                           font=(F, 10, "bold"), fill="#0a0a0a" if pid else MUTED)
            cv.create_text(x1, top + 56, text=str(s), font=(F, 9), fill=MUTED)
        cv.create_text(left + total * unit, top + 56, text=str(total), font=(F, 9), fill=MUTED)

    def _show_comparison(self, sims, pre):
        f = self.frames["cmp"]
        for w in f.winfo_children():
            w.destroy()
        card = self._card(f)
        card.pack(fill="x")
        tk.Label(card, text="Algorithm Comparison", font=(F, 12, "bold"), bg=CARD, fg=FG).pack(
            anchor="w", padx=16, pady=(14, 8))
        cols = ("algo", "tat", "wt", "rt")
        tv = ttk.Treeview(card, columns=cols, show="headings", height=len(sims), style="Dark.Treeview",
                          selectmode="none")
        tv.tag_configure("odd", background=ROW_B)
        for c, h, w in zip(cols, ("Algorithm", "Avg TAT", "Avg WT", "Avg RT"), (300, 100, 100, 100)):
            tv.heading(c, text=h)
            tv.column(c, width=w, anchor="w" if c == "algo" else "center")
        named = {algo_title(a, pre): s for a, s in sims.items()}
        for i, (name, s) in enumerate(named.items()):
            tv.insert("", "end", tags=("odd",) if i % 2 else (),
                      values=(name, f"{s['avg']['tat']:.2f}", f"{s['avg']['wt']:.2f}", f"{s['avg']['rt']:.2f}"))
        tv.pack(fill="x", padx=16)
        tk.Label(card, text="Short Comparison", font=(F, 11, "bold"), bg=CARD, fg=FG).pack(
            anchor="w", padx=16, pady=(16, 4))
        tk.Label(card, text=comparison_text(named), font=(F, 10), bg=CARD, fg=FG, justify="left",
                 wraplength=950, anchor="w").pack(anchor="w", padx=16, pady=(0, 16))


if __name__ == "__main__":
    App().mainloop()