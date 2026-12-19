"""The 3-minute working brief for one area: plain text, built only from what the executive entered.

It states facts and what is still open. It never says "go" or "no-go".
"""
from . import engine
from .catalog import ADVERSE, BRIEF_MAX_MINUTES, FAVORABLE, WORK_PHASES

RULE = '=' * 64


def _money(x):
    return f'${x:,.0f}k' if x == int(x) else f'${x:,.1f}k'


def _pct(m):
    return f"{m['variance_pct']:+.1f}%" if m['variance_pct'] is not None else f"{m['variance']:+g}"


def build_brief(ws):
    w = ws.work
    metrics = ws.metric_rows()
    adverse = [f"{m['name']} ({_pct(m)})" for m in metrics if m['signal'] == ADVERSE]
    favorable = [f"{m['name']} ({_pct(m)})" for m in metrics if m['signal'] == FAVORABLE]
    focus = ws.selected_row()
    headline, detail, _ = ws.condition_status()
    known, low, high, qualitative = ws.cost_summary()

    L = [
        f'3-MINUTE WORKING BRIEF - {ws.area.upper()}',
        'Experience proposes. Reality tests. You decide.',
        RULE,
    ]
    for label, value in (('Problem', w.problem), ('Objective', w.objective), ('Your thesis', w.approach)):
        L.append(f'{label + ":":<14}{value or "(not stated)"}')
    L += [f'{"Stress test:":<14}benefit {w.benefit_factor:.0%}, downside {w.downside_factor:.0%}', RULE, '']

    L.append('WHAT IS HAPPENING')
    L.append(f"  Adverse:   {', '.join(adverse) or 'none'}")
    L.append(f"  Favorable: {', '.join(favorable) or 'none'}")

    L += ['', 'OPTIONS (after stress test; facts, not a ranking)']
    for r in ws.option_rows():
        mark = '>' if focus and r['id'] == focus['id'] else ' '
        L.append(f"  {mark} {r['Option']} [{r['Funding']}]: invest {_money(r['Investment ($k)'])}, "
                 f"net upside {_money(r['Net upside ($k)'])}, downside {_money(r['Downside ($k)'])}, "
                 f"{r['Months']} mos")
    L.append(f"  Focus: {focus['Option'] if focus else 'none chosen (comparative view)'}")

    L += ['', 'WHAT MUST BE TRUE', f'  {detail}' if headline == 'Blocked' else f'  {headline}. {detail}']
    for c in ws.open_conditions():
        tag = ' [CRITICAL]' if c['critical'] else ''
        action = f" -> {c['action']}" if c['action'] else ' -> no action set'
        who = ', '.join(x for x in (c['owner'], c['due']) if x)
        L.append(f"  - {c['statement']} ({c['status']}){tag}{action}{f' ({who})' if who else ''}")

    L += ['', 'COST EXPOSURE',
          f'  Known {_money(known)} | Estimated {_money(low)}-{_money(high)} | '
          f"Not quantified: {', '.join(qualitative) or 'none'}"]

    if w.concerns:
        L += ['', 'CONCERNS', '  ' + '; '.join(w.concerns)]

    L += ['', 'NOTES']
    skipped = []
    for phase in WORK_PHASES:
        note = ws.note(phase).strip()
        if phase not in w.visited:
            skipped.append(phase)
        elif note:
            L.append(f'  [{phase}] {note}')
    if all(not ws.note(p).strip() for p in WORK_PHASES if p in w.visited):
        L.append('  (no notes recorded)')
    if skipped:
        L.append(f"  Not examined: {', '.join(skipped)}")

    L += ['', 'Unverified inputs are not established facts. Skipped phases are not inferred.']
    return '\n'.join(L)


def brief_fits(text):
    """(minutes to read, within the 3-minute target?)"""
    minutes = engine.reading_minutes(text)
    return minutes, minutes <= BRIEF_MAX_MINUTES


# ---------- the same brief, typeset (on screen, and as a file to print or save as PDF) ----------
_STYLE = """
.bd { font-family: 'IBM Plex Sans', 'Segoe UI', Helvetica, Arial, sans-serif; color: #1B2333;
      font-size: 10.5pt; line-height: 1.45; font-variant-numeric: tabular-nums; max-width: 46rem; }
.bd h1, .bd h2, .bd .motto { font-family: 'IBM Plex Serif', Georgia, serif; }
.bd header { border-bottom: 2px solid #1B2A4A; padding-bottom: 8pt; margin-bottom: 12pt;
             display: flex; justify-content: space-between; align-items: flex-end; gap: 16pt; }
.bd .kind { color: #5B6577; font-size: 9pt; margin: 0 0 2pt; }
.bd h1 { font-size: 22pt; font-weight: 600; color: #1B2A4A; margin: 0; line-height: 1.1; }
.bd .motto { font-style: italic; color: #5B6577; font-size: 9.5pt; margin: 0; text-align: right; }
.bd h2 { font-size: 12pt; font-weight: 600; color: #1B2A4A; margin: 16pt 0 5pt; padding-bottom: 3pt;
         border-bottom: 1px solid #D6DBE3; break-after: avoid; }
.bd .gate { border-left: 4px solid #8A94A6; background: #F6F7F9; padding: 7pt 10pt; margin: 0 0 4pt; }
.bd .gate.blocked { border-color: #A8322D; background: #FBF1F0; }
.bd .gate.open { border-color: #9A6A12; background: #FCF6EA; }
.bd .gate.clear { border-color: #2F6E4F; background: #EEF5F1; }
.bd .gate b { font-weight: 600; }
.bd .gate.blocked b { color: #A8322D; } .bd .gate.open b { color: #9A6A12; } .bd .gate.clear b { color: #2F6E4F; }
.bd dl { display: grid; grid-template-columns: 7.5rem 1fr; gap: 3pt 10pt; margin: 0; }
.bd dt { color: #5B6577; } .bd dd { margin: 0; }
.bd .ns { color: #8A94A6; font-style: italic; }
.bd table { width: 100%; border-collapse: collapse; font-size: 9.5pt; }
.bd th { text-align: left; font-weight: 500; color: #5B6577; border-bottom: 1px solid #1B2A4A;
         padding: 3pt 6pt 3pt 0; }
.bd td { border-bottom: 1px solid #E3E7ED; padding: 4pt 6pt 4pt 0; vertical-align: top; }
.bd .num { text-align: right; white-space: nowrap; }
.bd .adv { color: #A8322D; } .bd .fav { color: #2F6E4F; }
.bd tr.focus td { font-weight: 600; } .bd tr.focus td:first-child::before { content: '▸ '; color: #1B2A4A; }
.bd .crit { color: #A8322D; font-weight: 600; font-size: 8.5pt; }
.bd td.who { white-space: nowrap; }
.bd .figs { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10pt; }
.bd .figs small { display: block; color: #5B6577; font-size: 8.5pt; }
.bd .figs span { font-family: 'IBM Plex Serif', Georgia, serif; font-size: 15pt; color: #1B2A4A; }
.bd .note { color: #5B6577; font-size: 9pt; margin: 4pt 0 0; }
.bd ul { margin: 0; padding-left: 14pt; } .bd li { margin: 1pt 0; }
.bd footer { margin-top: 18pt; padding-top: 6pt; border-top: 1px solid #D6DBE3; color: #5B6577; font-size: 8.5pt; }
"""

_PAGE = """
@page { size: A4; margin: 12mm 15mm 12mm; }
html { background: #F1F3F6; }
body { margin: 0; padding: 28px 0; }
.sheet { background: #fff; max-width: 210mm; margin: 0 auto; padding: 16mm; box-sizing: border-box;
         box-shadow: 0 1px 3px rgba(27,42,74,.12); }
.bd { max-width: none; }
@media print {
  html { background: #fff; } body { padding: 0; } .sheet { box-shadow: none; padding: 0; max-width: none; }
  .bd { font-size: 9.2pt; line-height: 1.34; }
  .bd header { margin-bottom: 8pt; } .bd h2 { margin: 10pt 0 3pt; font-size: 11pt; }
  .bd dl { gap: 1.5pt 10pt; } .bd .gate { padding: 5pt 9pt; }
  .bd td { padding: 2pt 6pt 2pt 0; } .bd table { font-size: 8.8pt; }
  .bd .figs span { font-size: 12.5pt; } .bd footer { margin-top: 7pt; padding-top: 4pt; }
  .bd .note { margin-top: 2pt; }
  .bd tr, .bd .gate { break-inside: avoid; }
}
"""


def _e(x):
    import html
    return html.escape(str(x))


def _gate_html(headline, detail, blockers):
    if blockers:
        items = ''.join(f"<li>{_e(c['statement'])} ({_e(c['status'].lower())})</li>" for c in blockers)
        n = len(blockers)
        return (f'<div class="gate blocked"><b>Blocked by {n} critical condition{"s" if n > 1 else ""}</b>'
                f'<ul>{items}</ul></div>')
    if headline == 'Open items':
        return f'<div class="gate open"><b>Open items.</b> {_e(detail)}</div>'
    if headline.startswith('All'):
        return f'<div class="gate clear"><b>{_e(headline)}.</b> {_e(detail)}</div>'
    return f'<div class="gate">{_e(detail)}</div>'


def build_brief_body(ws, date_text=''):
    """The brief as an HTML fragment wrapped in <div class="bd">. Same facts as build_brief."""
    w = ws.work
    metrics = ws.metric_rows()
    focus = ws.selected_row()
    headline, detail, blockers = ws.condition_status()
    known, low, high, qualitative = ws.cost_summary()

    def val(x):
        return _e(x) if x else '<span class="ns">Not stated</span>'

    H = ['<div class="bd"><header><div>',
         f'<p class="kind">Working brief{(" · " + _e(date_text)) if date_text else ""}</p>',
         f'<h1>{_e(ws.area)}</h1></div>',
         '<p class="motto">Experience proposes.<br>Reality tests. You decide.</p></header>',
         _gate_html(headline, detail, blockers),
         '<h2>The question</h2><dl>',
         f'<dt>Problem</dt><dd>{val(w.problem)}</dd>',
         f'<dt>Objective</dt><dd>{val(w.objective)}</dd>',
         f'<dt>Your thesis</dt><dd>{val(w.approach)}</dd>']
    if w.concerns:
        H.append(f"<dt>Concerns</dt><dd>{'; '.join(_e(c) for c in w.concerns)}</dd>")
    H.append('</dl>')

    off = [m for m in metrics if m['signal'] in (ADVERSE, FAVORABLE)]
    H.append('<h2>What is happening</h2>')
    if off:
        H.append('<table><tr><th>Measure</th><th class="num">Plan</th><th class="num">Actual</th>'
                 '<th class="num">Gap</th><th>Signal</th></tr>')
        for m in sorted(off, key=lambda m: (m['signal'] != ADVERSE, -abs(m['variance_pct'] or 0))):
            cls = 'adv' if m['signal'] == ADVERSE else 'fav'
            H.append(f"<tr><td>{_e(m['name'])}</td><td class='num'>{m['expected']:g}</td>"
                     f"<td class='num'>{m['actual']:g}</td><td class='num {cls}'>{_e(_pct(m))}</td>"
                     f"<td class='{cls}'>{_e(m['signal'])}</td></tr>")
        H.append('</table>')
    else:
        H.append('<p>All measures are on target.</p>')

    rows = ws.option_rows()
    H.append('<h2>Options</h2>')
    if rows:
        H.append('<table><tr><th>Option</th><th>Funding</th><th class="num">Invest</th>'
                 '<th class="num">Net upside</th><th class="num">Downside</th><th class="num">Months</th></tr>')
        for r in rows:
            cls = ' class="focus"' if focus and r['id'] == focus['id'] else ''
            H.append(f"<tr{cls}><td>{_e(r['Option'])}</td><td>{_e(r['Funding'])}</td>"
                     f"<td class='num'>{_money(r['Investment ($k)'])}</td>"
                     f"<td class='num'>{_money(r['Net upside ($k)'])}</td>"
                     f"<td class='num'>{_money(r['Downside ($k)'])}</td><td class='num'>{r['Months']}</td></tr>")
        H.append('</table>')
    H.append(f'<p class="note">After the stress test (benefit {w.benefit_factor:.0%}, downside '
             f'{w.downside_factor:.0%}). Facts, not a ranking. Focus: '
             f"{_e(focus['Option']) if focus else 'none chosen (comparative view)'}.</p>")

    open_c = sorted(ws.open_conditions(), key=lambda c: not c['critical'])  # critical first
    H.append('<h2>What must be true, and who acts</h2>')
    if open_c:
        H.append('<table><tr><th>Open condition</th><th>Status</th><th>Action</th><th>Owner, due</th></tr>')
        for c in open_c:
            crit = ' <span class="crit">Critical</span>' if c['critical'] else ''
            action = _e(c['action']) if c['action'] else '<span class="ns">No action set</span>'
            who = ', '.join(_e(x) for x in (c['owner'], c['due']) if x) or '<span class="ns">–</span>'
            H.append(f"<tr><td>{_e(c['statement'])}{crit}</td><td>{_e(c['status'])}</td>"
                     f"<td>{action}</td><td class='who'>{who}</td></tr>")
        H.append('</table>')
    else:
        H.append('<p>Every stated condition is marked Supported.</p>')

    H += ['<h2>Cost exposure</h2><div class="figs">',
          f'<div><small>Known</small><span>{_money(known)}</span></div>',
          f'<div><small>Estimated range</small><span>{_money(low)}–{_money(high)}</span></div>',
          f'<div><small>Not yet in dollars</small><span>{len(qualitative)}</span></div></div>']
    if qualitative:
        H.append(f"<p class='note'>Not yet in dollars: {_e(', '.join(qualitative))}</p>")

    notes = [(p, ws.note(p).strip()) for p in WORK_PHASES if p in w.visited and ws.note(p).strip()]
    skipped = [p for p in WORK_PHASES if p not in w.visited]
    H.append('<h2>Notes</h2>')
    if notes:
        H.append('<dl>' + ''.join(f'<dt>{_e(p[3:])}</dt><dd>{_e(n)}</dd>' for p, n in notes) + '</dl>')
    else:
        H.append('<p class="ns">No notes recorded.</p>')
    if skipped:
        H.append(f"<p class='note'>Not examined: {_e(', '.join(p[3:] for p in skipped))}.</p>")

    H.append('<footer>Unverified inputs are not established facts. Skipped phases are not inferred. '
             'This brief measures and compares; it does not decide.</footer></div>')
    return '\n'.join(H)


def build_brief_html(ws, date_text='', font_css=''):
    """A complete, self-contained HTML page: open it in any browser and print or save as PDF."""
    title = f'Working brief – {ws.area}'
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{_e(title)}</title>'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<style>{font_css}{_STYLE}{_PAGE}</style></head><body><div class="sheet">'
            f'{build_brief_body(ws, date_text)}</div></body></html>')


BRIEF_STYLE = _STYLE
