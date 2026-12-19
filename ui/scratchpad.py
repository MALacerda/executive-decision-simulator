"""Scratch pad: think freely; nothing enters the model until you choose to add it."""
import streamlit as st

from simulator.catalog import EXAMPLE_NOTES
from simulator.engine import parse_notes

from .state import bind, money, value, ws
from .style import html_block

HELP = """Lines the reader understands (anything else stays here untouched). Money in $k.

```
Problem: …        Objective: …        Approach: …
Concerns: first; second
Metric: Scrap rate (%) | 2.0 | 3.1 | lower
Option: Dual sourcing | 60 | 130 | 65 | 8
Condition [External] (Critical): Supplier accepts penalties
Cost: Engineering hours | known | 20
Cost: Tooling | estimated | 40-60
Cost: Customer credibility | qualitative
```
Conditions can also carry (Supported) or (Challenged); the default is Unresolved."""


def _read():
    st.session_state.parsed = parse_notes(ws().scratch)


def _apply():
    n = ws().apply_notes(st.session_state.pop('parsed'))
    st.session_state.flash = f'Added to {ws().area}: framing plus {n} new item(s).'


def _example():
    current = ws().scratch.rstrip()  # never overwrite the executive's own notes
    ws().set_scratch(f'{current}\n\n{EXAMPLE_NOTES}' if current else EXAMPLE_NOTES)
    st.session_state.pop('parsed', None)


def _preview(p):
    lines = []
    for label, field in (('Problem', 'problem'), ('Objective', 'objective'), ('Thesis', 'approach')):
        if p[field]:
            lines.append(f'- **{label}:** {p[field]}')
    lines += [f'- **Concern:** {c}' for c in p['concerns']]
    lines += [f"- **Measure:** {m['name']} (plan {m['expected']:g}, actual {m['actual']:g})" for m in p['metrics']]
    lines += [f"- **Option:** {o['name']} ({money(o['investment'])} in)" for o in p['options']]
    lines += [f"- **Condition:** {c['statement']}{' (critical)' if c['critical'] else ''}" for c in p['conditions']]
    lines += [f"- **Cost:** {c['name']} ({c['kind'].lower()})" for c in p['costs']]
    return lines


def render_scratchpad(title=True):
    w = ws()
    html_block(('<p class="pad-title">Scratch pad</p>' if title else '') +
               '<p class="pad-sub">Call notes, flight thoughts, half-formed ideas. Saved automatically. '
               'Nothing reaches the model until you add it.</p>')
    st.text_area('Scratch pad', height=260, label_visibility='collapsed', key=bind('scratch', w.scratch),
                 on_change=lambda: ws().set_scratch(value('scratch')),
                 placeholder='Problem: …\nCondition [Stakeholder] (Critical): …\nOr just think out loud.')
    st.button('Read notes into the model…', width='stretch', on_click=_read, icon=':material/input:',
              help='Preview what can be added to the open area. Nothing is added until you confirm.')
    c1, c2 = st.columns(2)
    c1.button('Load example', width='stretch', on_click=_example)
    c2.download_button('Export .txt', w.scratch or ' ', file_name='scratchpad.txt', mime='text/plain',
                       width='stretch', icon=':material/download:')

    parsed = st.session_state.get('parsed')
    if parsed is not None:
        with st.container(border=True):
            found = _preview(parsed)
            if found:
                st.markdown(f'**Ready to add to {w.area}:**\n' + '\n'.join(found))
                a, b = st.columns(2)
                a.button(f'Add to {w.area}', type='primary', width='stretch', on_click=_apply)
                b.button('Discard', width='stretch', on_click=lambda: st.session_state.pop('parsed', None))
            else:
                st.markdown('Nothing in the notes matches the formats below yet.')
                st.button('Close', on_click=lambda: st.session_state.pop('parsed', None))
            if parsed['unread']:
                st.caption(f"{len(parsed['unread'])} line(s) left as free notes.")
    with st.expander('Note formats the reader understands'):
        st.markdown(HELP)
