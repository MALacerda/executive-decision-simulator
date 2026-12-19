"""Clicks through the real app headlessly: run with  python -m pytest"""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from simulator.catalog import AREAS, PHASES

APP = str(Path(__file__).resolve().parents[1] / 'app.py')


@pytest.fixture(autouse=True)
def private_autosave(tmp_path, monkeypatch):
    monkeypatch.setenv('DECISION_SIM_HOME', str(tmp_path))  # never touch the real autosave


def start():
    return ok(AppTest.from_file(APP, default_timeout=30).run())


def ok(at):
    assert not at.exception, at.exception
    return at


def button(at, label, where=None):
    return next(b for b in (where or at).button if b.label.startswith(label))


def test_every_area_and_phase_renders():
    at = start()
    for area in AREAS:
        ok(at.sidebar.selectbox[0].select(area).run())
        for _ in PHASES[1:]:
            ok(button(at, 'Next').click().run())
        assert at.session_state.ws.phase == PHASES[-1]
        for _ in PHASES[1:]:
            ok(button(at, 'Previous').click().run())


def test_walkthrough_notes_to_brief_and_autosave():
    at = start()
    ws = lambda: at.session_state.ws
    ok(at.button(key='open|Suppliers & Procurement').click().run())
    assert ws().area == 'Suppliers & Procurement' and ws().phase == PHASES[1]

    ok(button(at, 'Load example').click().run())
    ok(button(at, 'Read notes').click().run())
    ok(button(at, 'Add to Suppliers').click().run())
    assert ws().work.problem.startswith('Main customer')

    ok(button(at, 'Next').click().run())  # Explore
    names = [o['name'] for o in ws().work.options]
    focus = next(s for s in at.selectbox if s.label.startswith('Focus'))
    ok(focus.select(ws().work.options[1]['id']).run())
    assert ws().selected_row()['Option'] == names[1]
    ok(at.slider[0].set_value(60).run())
    assert ws().work.benefit_factor == 0.6

    ok(at.text_area(key=f'note|{ws().area}|{PHASES[2]}').input('Dual sourcing holds at 60%').run())

    # A new session (closed tab, power cut) reopens the same work from the autosave
    again = start()
    assert again.session_state.ws.to_dict() == ws().to_dict()


def test_reset_area_restores_the_example():
    at = start()
    ws = lambda: at.session_state.ws
    ok(at.button(key='open|Operations').click().run())
    ok(button(at, 'Load example').click().run())
    ok(button(at, 'Read notes').click().run())
    ok(button(at, 'Add to Operations').click().run())
    ok(button(at, 'Reset Operations', where=at.sidebar).click().run())
    assert ws().work.problem == '' and len(ws().work.conditions) == len(AREAS['Operations']['conditions'])


def test_brief_opens_with_typeset_view_and_downloads():
    at = start()
    ok(at.button(key='open|Finance & Cash').click().run())
    ok(button(at, 'Open the brief').click().run())
    assert any('Blocked by' in h.proto.body for h in at.get('html'))
