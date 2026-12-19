import streamlit as st

from simulator.catalog import AREAS, OVERVIEW, PHASES

from .state import bind, value, ws
from .style import esc, gate_class, html_block, usd


def render_context_strip():
    """Masthead plus the ledger band: area, focus option, conditions, cost exposure."""
    w = ws()
    if w.phase == OVERVIEW:
        html_block('<div class="mast"><div><h1>The business, area by area</h1>'
                   '<p>What is happening in each area, and what still stands in the way.</p></div></div>')
        return
    headline, _, blockers = w.condition_status()
    focus = w.selected_row()
    known, low, high, qual = w.cost_summary()
    a = w.work
    if blockers:
        cond = f'Blocked by {len(blockers)} critical condition' + ('s' if len(blockers) > 1 else '')
    else:
        cond = headline
    cost = f'{usd(known)} known, {usd(low)}–{usd(high)} estimated'
    stress = f'{a.benefit_factor:.0%} and {a.downside_factor:.0%}'
    html_block(
        f'<div class="mast"><div><h1>{esc(w.area)}</h1><p>{esc(AREAS[w.area]["question"])}</p></div></div>'
        f'<div class="ledger">'
        f'<div><small>Focus option</small><b>{esc(focus["Option"]) if focus else "Comparing all"}</b></div>'
        f'<div class="is-{gate_class(headline)}"><small>Conditions</small><b>{esc(cond)}</b></div>'
        f'<div><small>Cost exposure</small><b>{cost}</b></div>'
        f'<div><small>Stress test: benefit, downside</small><b>{stress}</b></div>'
        f'</div>')


def _on_nav():
    if value('nav'):  # clicking the active phase again deselects it; ignore that
        ws().go_to_phase(value('nav'))


def render_phase_nav():
    st.segmented_control('Phase', PHASES, key=bind('nav', ws().phase), on_change=_on_nav,
                         label_visibility='collapsed')
