import streamlit as st

from simulator import Workspace, storage
from simulator.catalog import AREAS

from .brief_panel import open_brief
from .state import bind, replace_workspace, value, ws
from .style import esc, html_block


def _import_file():
    uploaded = value('upload')
    if uploaded is None:
        return
    try:
        new = Workspace.from_json(uploaded.getvalue().decode('utf-8'), into=ws())
    except Exception as e:  # keep the current work and say why
        st.session_state.flash = f'Could not load that file: {e}'
        return
    replace_workspace(new)
    st.session_state.flash = 'File loaded.'


def _start_fresh():
    storage.keep_copy()
    replace_workspace(Workspace())
    st.session_state.flash = 'Started fresh. The previous work was kept as autosave-before-reset.json.'


def render_sidebar():
    w = ws()
    with st.sidebar:
        html_block('<p class="brand">Executive Decision Simulator</p>'
                   '<p class="motto">Experience proposes. Reality tests. You decide.</p>')

        st.selectbox('Business area', list(AREAS), key=bind('area', w.area),
                     on_change=lambda: ws().set_area(value('area')))
        html_block(f'<p class="side-q">{esc(AREAS[w.area]["question"])}</p>')
        if st.button('Open the brief', type='primary', width='stretch', icon=':material/description:'):
            open_brief()

        st.divider()
        saved_at = st.session_state.get('saved_at')
        if saved_at:
            html_block(f'<p class="saved"><i></i>Saved at {saved_at:%H:%M}</p>')
        else:
            html_block('<p class="saved warn"><i></i>Not saved yet. Use Export to keep a copy.</p>')

        st.download_button('Export workspace (.json)', w.to_json(), file_name='decision_workspace.json',
                           mime='application/json', width='stretch', icon=':material/download:')
        st.file_uploader('Import a workspace (.json)', type=['json'], key='upload')
        if value('upload') is not None:
            st.button('Load this file', width='stretch', on_click=_import_file,
                      help='A workspace file replaces the current work. A single-case file is added to the open area.')

        with st.popover('Reset…', width='stretch', icon=':material/restart_alt:'):
            st.button(f'Reset {w.area} to the starting example', width='stretch',
                      on_click=lambda: ws().reset_area())
            st.button('Start fresh: all areas', width='stretch', on_click=_start_fresh)

        st.caption('Runs on this computer only. Nothing is sent online.')
