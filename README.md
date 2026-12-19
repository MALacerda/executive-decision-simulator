# Executive Decision Simulator

Version 1.0

A simple, deterministic tool for CEOs and directors to see what is happening in the business,
understand why results did or did not materialize, test alternatives, reality-check them with
clients, suppliers, banks and staff, understand the costs, and plan the changes, all in a
brief that takes under 3 minutes to read.

Every screen opens with one sentence that states the situation in figures, and the brief is a
typeset one-page document you can print or save as PDF.

**It never decides.** It measures, compares and shows what is still open. The brief says
"Blocked by: customer approval", never "go" or "no-go".

## Start it

**Windows:** double-click `Start Simulator (Windows).bat`.
**Mac:** double-click `Start Simulator (Mac).command`. The first time, right-click and choose Open.

The first start installs what it needs (internet needed once, about a minute). After that it works
with no internet: office, plane, hotel. It needs Python 3.10 or newer ([python.org](https://www.python.org/downloads/)).

From a terminal instead: `pip install -r requirements.txt`, then `streamlit run app.py`.

## Your work is saved automatically

Every change is saved on this computer as it happens, so a closed tab, a flat battery or a power cut
loses nothing. Opening the app again brings you back where you were.

- Windows: `C:\Users\<you>\.decision_simulator\autosave.json`
- Mac: `/Users/<you>/.decision_simulator/autosave.json`

**Export workspace** saves a copy you can keep or move to another laptop. **Import** loads it back.
A single-case file from the earlier prototype can also be imported: it is added to the area that is open.
**Start fresh** keeps the previous work as `autosave-before-reset.json`.

Open the app in one browser tab at a time: two tabs share the same autosave, and the last change wins.

**Confidentiality:** the app only answers on this computer (`localhost`). Others on hotel or office
Wi-Fi cannot reach it, and nothing is sent online. Don't put it on a public website or a public
GitHub repository with real company figures.

## How it works

Six business areas, each with its own figures, options, conditions, costs and notes:
Operations · Clients & Demand · Business Development · Suppliers & Procurement · Finance & Cash ·
Costs & Efficiency. The starting figures are examples: overwrite them with yours.

| Phase | Question |
|---|---|
| 0. Overview | What is happening across the business, and where is something blocked? |
| 1. Diagnose | Plan vs actual: what is off, and why? |
| 2. Explore | Which options are worth testing? What if benefits fall short? (stress test) |
| 3. Reality Check | What must be true, inside, outside and with stakeholders? Which are critical? |
| 4. Costs | What will it cost: known, estimated range, or not yet quantified? |
| 5. Act | For each open condition: the action, owner and date |

**The brief:** "Open the brief" shows it as a document. "Download to print or save as PDF" gives a
single HTML file with its fonts inside; open it in any browser and choose Print, then Save as PDF, for one
A4 page. A plain-text version is there for email.

**Scratch pad:** write freely. "Read notes into the model…" shows what it understood, and nothing
is added until you confirm. Lines it does not recognise stay as free notes. The formats are listed
under "Note formats the reader understands". Use a dot or a comma for decimals, and no thousands separators.

## For whoever maintains it

| File | Holds | Change it when… |
|---|---|---|
| `simulator/catalog.py` | Areas, starting figures, options, conditions, costs, wording of prompts | adding or editing an area |
| `simulator/engine.py` | Calculations and the notes reader | a formula or note format changes |
| `simulator/workspace.py` | The executive's work and every allowed change to it; save/load; single-case import | something new must be remembered |
| `simulator/storage.py` | Autosave on this computer | the save location changes |
| `simulator/brief.py` | The 3-minute brief | its wording or layout changes |
| `ui/` | One file per part of the screen | that part of the screen changes |
| `ui/style.py` + `.streamlit/config.toml` | Colours, type, the stylesheet | the look changes (keep the two in step) |
| `ui/charts.py` | The gap and upside/downside charts | a chart changes |
| `static/fonts/` | IBM Plex Sans and Serif (SIL Open Font License), so it looks the same offline | rarely |
| `app.py` | Page layout only | the layout changes |

`simulator/` has no screen code, so the logic is tested on its own. Run `python -m pytest`
(`pip install pytest` first). The tests never touch your real autosave.
