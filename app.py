"""Executive Decision Simulator 1.0 - entry point.   Run:  streamlit run app.py

This file only lays out the page. Business areas and starting figures live in
simulator/catalog.py, calculations in simulator/engine.py, the executive's work
in simulator/workspace.py, autosave in simulator/storage.py, screens in ui/.
"""
import streamlit as st

from simulator import storage
from simulator.catalog import OVERVIEW
from ui.header import render_context_strip, render_phase_nav
from ui.phases import render_phase
from ui.scratchpad import render_scratchpad
from ui.sidebar import render_sidebar
from ui.state import ws
from ui.style import inject

st.set_page_config(page_title='Executive Decision Simulator', page_icon=':material/balance:', layout='wide')

# Every change arrives through a callback that runs before this script, so saving here
# captures it at once - nothing is lost if the laptop closes or the power goes.
st.session_state.saved_at = storage.save(ws())  # first call also loads the last autosave

inject()
render_sidebar()
render_context_strip()
render_phase_nav()
if st.session_state.get('flash'):
    st.toast(st.session_state.pop('flash'))

if ws().phase == OVERVIEW:  # the board gets the full width; the scratch pad waits below it
    render_phase()
    with st.expander('Scratch pad', icon=':material/edit_note:'):
        render_scratchpad(title=False)
else:
    main_col, side_col = st.columns([2.6, 1], gap='large')
    with main_col:
        render_phase()
    with side_col:
        render_scratchpad()
