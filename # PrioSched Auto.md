# PrioSched Auto
**Automated CPU Scheduling Computation Using FCFS, SJF, SRTF, and Priority Algorithms**

PT 101 – Platform Technologies · Final Project (Topic 1: CPU Scheduling)
Batangas State University – Alangilan Campus · College of Informatics and Computing Sciences
1st Semester, AY 2026–2027

`Python` `Tkinter GUI` `Tests`

---

## About

CPU scheduling decides which process gets the CPU next. A good schedule keeps waiting time low, but each algorithm trades speed against fairness in a different way.

PrioSched Auto computes everything from the user's input, with no hard-coded results. It simulates FCFS, non-preemptive SJF, preemptive SRTF, and Priority Scheduling (preemptive or non-preemptive). For each run it draws a Gantt chart, computes CT, TAT, WT and RT for every process, shows the average of each metric, and compares the algorithms.

## Features

- Four algorithms: FCFS, SJF (non-preemptive), SRTF (preemptive), and Priority (preemptive or non-preemptive, chosen by the user)
- Color-coded Gantt chart, including idle CPU time
- Per-process AT, BT, Priority, CT, TAT, WT and RT, plus average TAT, WT and RT
- Step-by-step trace showing the ready queue and the process chosen at each decision
- Compare All mode, with a short written comparison of the four algorithms
- Process table with add, edit and delete, plus CSV import and export
- Tie-breaking rule: Arrival Time or Process ID
- Input validation: empty or duplicate IDs, non-integer values, negative values, and burst time of 0 or less
- Dark, card-style interface
- 8 built-in test cases with hand-computed expected results

## Project Structure

```
PrioSched Auto/
├── cpu_scheduler.py        # Scheduling engine (simulate) + Tkinter GUI
├── test_cpu_scheduler.py   # 8 test cases (expected vs. actual)
└── README.md               # This file
```

The scheduling engine has no GUI code, so it can be tested without opening a window.

## Getting Started

**Requires:** Python 3.8 or newer with Tkinter (included with the standard installer on Windows and macOS; on Linux run `sudo apt install python3-tk`). No other packages are needed.

```bash
git clone <your-repository-url>
cd <repository-folder>
python cpu_scheduler.py
```

| Command | Action |
|---|---|
| `python cpu_scheduler.py` | Launch the GUI |
| `python -m unittest test_cpu_scheduler -v` | Run the test suite |

Run both commands from the folder that contains `cpu_scheduler.py`.

## User Guide

**Inputs:** for each process, a Process ID, Arrival Time, Burst Time and Priority; then the algorithm, the Priority mode, and the tie-breaking rule.

**GUI steps**

1. In **Add New Process**, enter the Arrival Time, Burst Time and Priority. The Process ID fills in automatically.
2. Click **Add Process**. Repeat for every process, or click **Load Sample**.
3. Under **Simulation Settings**, choose the algorithm, the Priority mode, and the tie-breaking rule.
4. Click **Run Simulation**.
5. Read the results in the **Gantt & Metrics**, **Step-by-Step Trace** and **Comparison** tabs.

**Input fields**

- **Process ID:** the name of the process. It is filled in automatically (P1, P2, …) and must be unique.
- **Arrival Time (AT):** the time the process enters the ready queue. Use a whole number of 0 or more.
- **Burst Time (BT):** the CPU time the process needs. Use a whole number greater than 0.
- **Priority:** used by Priority Scheduling. Use a whole number of 0 or more. A lower number means a higher priority.

**Buttons**

- **Add Process / Save Changes:** adds a new process, or saves the edit.
- **✎ (on a row):** loads that process into the form for editing.
- **✕ (on a row):** deletes that process.
- **Load Sample:** fills the table with the sample processes.
- **Export / Import:** saves to or loads from a CSV file with the columns Process ID, Arrival Time, Burst Time, Priority (the header row is optional).
- **Clear All:** removes every process.
- **Run Simulation:** validates the input and runs the selected algorithm.

**Simulation settings**

- **Algorithm:** FCFS, SJF, SRTF, Priority, or Compare All.
- **Priority Mode:** Non-Preemptive or Preemptive. This applies only to Priority Scheduling.
- **Tie-Breaking Rule:** when two processes tie, *Arrival Time* picks the earlier arrival and *Process ID* picks the one entered first.

**Reading the output**

- **Gantt chart:** each colored block is a process running. The number under the left edge of a block is its start time. "Idle" means no process had arrived yet.
- **CT (Completion Time):** the time the process finishes.
- **TAT (Turnaround Time):** CT − AT.
- **WT (Waiting Time):** TAT − BT.
- **RT (Response Time):** first start time − AT.
- **Average tiles:** the average TAT, WT and RT over all processes.
- **Step-by-Step Trace tab:** the ready queue and the chosen process at every decision, and when each process finished.
- **Comparison tab:** the averages of all four algorithms and a short written comparison.

## Sample Data

The **Load Sample** button fills in these five processes (lower priority number = higher priority):

| Process | AT | BT | Priority |
|---|---|---|---|
| P1 | 0 | 5 | 2 |
| P2 | 1 | 3 | 1 |
| P3 | 2 | 8 | 3 |
| P4 | 3 | 6 | 1 |
| P5 | 4 | 2 | 2 |

Results for the sample (tie-break: Arrival Time):

| Algorithm | Avg TAT | Avg WT | Avg RT |
|---|---|---|---|
| FCFS | 13.00 | 8.20 | 8.20 |
| SJF | 10.40 | 5.60 | 5.60 |
| SRTF | 10.00 | 5.20 | 4.20 |
| Priority (non-preemptive) | 11.40 | 6.60 | 6.60 |
| Priority (preemptive) | 11.60 | 6.80 | 5.00 |

For this workload, SRTF gives the lowest average waiting and response time.

## How the Algorithms Work

```
TAT = CT − AT
WT  = TAT − BT
RT  = first start time − AT
```

| Algorithm | Type | Picks the process with |
|---|---|---|
| FCFS | Non-preemptive | The earliest arrival time |
| SJF | Non-preemptive | The smallest burst time |
| SRTF | Preemptive | The smallest remaining burst time |
| Priority | Either | The smallest priority number |

**Simulation engine** (`simulate()` in `cpu_scheduler.py`) advances one time unit at a time:

1. Collect the ready processes (arrived and not yet finished).
2. If none are ready, the CPU is idle for this time unit.
3. Non-preemptive algorithms keep the running process until it finishes. Preemptive algorithms choose again every time unit, and a running process is not preempted on an exact tie.
4. Choose the process with the smallest key: the selection value, then the tie-break value, then the input order.
5. Run it for one time unit. Record its first start time, and record CT when its remaining burst reaches 0.
6. Merge consecutive time units of the same process into Gantt segments, then compute TAT, WT, RT and the averages.

## Testing Evidence

```
python -m unittest test_cpu_scheduler -v      # Ran 8 tests ... OK
```

Expected values were computed by hand before running the program.

| # | Test case | Expected | Actual | Result |
|---|---|---|---|---|
| 1 | FCFS: P1 (0, 24), P2 (0, 3), P3 (0, 3) | Avg TAT / WT / RT = 27.00 / 17.00 / 17.00 | 27.00 / 17.00 / 17.00 | ✅ |
| 2 | SJF: P1 (0, 7), P2 (2, 4), P3 (4, 1), P4 (5, 4) | Gantt P1 0–7, P3 7–8, P2 8–12, P4 12–16; avg WT 4.00 | Same | ✅ |
| 3 | SRTF: same input as test 2 | Gantt P1 0–2, P2 2–4, P3 4–5, P2 5–7, P4 7–11, P1 11–16; avg WT 3.00, avg RT 0.50 | Same | ✅ |
| 4 | Priority, non-preemptive: sample data | Gantt P1, P2, P4, P5, P3; avg TAT / WT / RT = 11.40 / 6.60 / 6.60 | Same | ✅ |
| 5 | Priority, preemptive: sample data | P2 preempts P1 at time 1; avg TAT / WT / RT = 11.60 / 6.80 / 5.00 | Same | ✅ |
| 6 | CPU idle gap: A (AT 5, BT 2), FCFS | Idle 0–5, A 5–7; CT 7, TAT 2, WT 0, RT 0 | Same | ✅ |
| 7 | Duplicate Process ID | Rejected with an error | Rejected | ✅ |
| 8 | Burst time of 0 | Rejected with an error | Rejected | ✅ |

## Team and Contributions

Group: *(group name)*

| # | Member | Role |
|---|---|---|
| 1 | *(Surname, First name, M.I.)* | Group Leader / *(role)* |
| 2 | | |
| 3 | | |
| 4 | | |

Course: PT 101 – Platform Technologies
Instructor: *(instructor's name)*

The full contribution record is in the instructor-provided Google Spreadsheet.

## References and Disclosure

- Silberschatz, Galvin, Gagne, *Operating System Concepts* (CPU scheduling chapter)
- Python `tkinter` documentation: https://docs.python.org/3/library/tkinter.html

**Tools and assistance used:** *(edit to match what your group actually did)*

- Claude AI (Anthropic): helped write and restyle the code and the documentation.
- Python and Tkinter: programming language and GUI library.