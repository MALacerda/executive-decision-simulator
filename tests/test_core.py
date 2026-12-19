"""Core checks (no screens): run with  python -m pytest"""
import json

import pytest

from simulator import Workspace, brief_fits, build_brief, build_brief_html, storage
from simulator.catalog import AREAS, CHALLENGED, EXAMPLE_NOTES, SUPPORTED, UNRESOLVED, WORK_PHASES
from simulator.engine import condition_status, cost_summary, parse_notes, variance


# ---------- calculations ----------
def test_variance_signals():
    assert variance(100, 110)['signal'] == 'Favorable'
    assert variance(100, 110, higher_is_better=False)['signal'] == 'Adverse'
    assert variance(100, 100)['signal'] == 'On target'
    assert variance(0, -1.8)['variance_pct'] is None  # no % against a zero plan


def _cond(status, critical=False, statement='x'):
    return dict(statement=statement, status=status, critical=critical)


def test_condition_status_names_blockers_instead_of_a_verdict():
    head, detail, blockers = condition_status([_cond(SUPPORTED), _cond(UNRESOLVED, True, 'Client signs')])
    assert head == 'Blocked' and 'Client signs' in detail and len(blockers) == 1
    assert condition_status([_cond(SUPPORTED), _cond(CHALLENGED)])[0] == 'Open items'
    assert condition_status([_cond(SUPPORTED)])[0] == 'All stated conditions supported'
    assert condition_status([])[0] == 'No conditions recorded'


def test_cost_summary_keeps_certainty_apart():
    costs = [dict(name='a', kind='Known', low=20, high=20), dict(name='b', kind='Estimated', low=40, high=60),
             dict(name='c', kind='Qualitative', low=None, high=None)]
    assert cost_summary(costs) == (20, 40, 60, ['c'])


# ---------- notes reader ----------
def test_notes_reader_reads_every_format_and_guesses_nothing():
    p = parse_notes(EXAMPLE_NOTES)
    assert p['problem'].startswith('Main customer') and p['approach'].startswith('Modify')
    assert len(p['concerns']) == 2 and len(p['metrics']) == 1 and len(p['options']) == 1
    assert [c['critical'] for c in p['conditions']] == [False, True]
    assert p['conditions'][1]['dimension'] == 'Stakeholder'
    assert [(c['kind'], c['low'], c['high']) for c in p['costs']] == [
        ('Known', 20, 20), ('Estimated', 40, 60), ('Qualitative', None, None)]
    assert p['unread'] == ['Call with Operations & Commercial leads']


def test_notes_reader_aliases_go_to_the_right_place():
    # single-case files put these in the wrong boxes
    p = parse_notes('Goal: Cut logistics cost 10%\nThesis: consolidate carriers\nIssue: freight up 60%')
    assert (p['problem'], p['objective'], p['approach']) == (
        'freight up 60%', 'Cut logistics cost 10%', 'consolidate carriers')


def test_notes_reader_skips_malformed_lines():
    p = parse_notes('Option: Only a name\nCost: X | sometimes | 5\nMetric: Yield | abc | 3')
    assert p['options'] == [] and p['costs'] == [] and p['metrics'] == []
    assert len(p['unread']) == 3


def test_apply_notes_adds_without_duplicates():
    ws = Workspace()
    ws.set_area('Operations')
    first = ws.apply_notes(parse_notes(EXAMPLE_NOTES))
    again = ws.apply_notes(parse_notes(EXAMPLE_NOTES))
    assert first > 0 and again == 0
    assert ws.work.problem.startswith('Main customer')


# ---------- workspace ----------
def test_every_area_starts_with_figures_options_conditions_costs():
    ws = Workspace()
    for area in AREAS:
        a = ws.areas[area]
        assert a.metrics and a.options and a.conditions and a.costs, area
        assert condition_status(a.conditions)[0] == 'Blocked'  # each example has one open critical


def test_areas_keep_their_own_work():
    ws = Workspace()
    ws.open_area('Operations')
    ws.set_note('ops note')
    ws.select_option(ws.work.options[0]['id'])
    ws.open_area('Finance & Cash')
    assert ws.note() == '' and ws.work.selected_option is None
    ws.open_area('Operations')
    assert ws.note() == 'ops note' and ws.selected_row()['Option'] == 'Add shift'


def test_table_edits_map_to_the_right_rows():
    ws = Workspace()
    ids = [c['id'] for c in ws.work.conditions]
    added, deleted = ws.apply_table_edits(
        'conditions', ids,
        edited={1: {'status': SUPPORTED}, 2: {'statement': ''}},   # empty statement is refused
        added=[{'statement': 'Customs clears parts in 5 days', 'critical': True}, {'critical': False}],
        deleted=[0])
    rows = ws.work.conditions
    assert (added, deleted) == (1, 1)
    assert rows[0]['id'] == ids[1] and rows[0]['status'] == SUPPORTED
    assert rows[1]['statement']  # kept its old text
    assert rows[-1]['statement'] == 'Customs clears parts in 5 days' and rows[-1]['critical']


def test_bad_values_are_cleaned():
    ws = Workspace()
    ids = [o['id'] for o in ws.work.options]
    ws.apply_table_edits('options', ids, edited={0: {'investment': -50, 'funding': 'Crypto', 'months': 'abc'}})
    o = ws.work.options[0]
    assert o['investment'] == 0 and o['funding'] == 'Internal cash' and o['months'] == 3
    cid = [c['id'] for c in ws.work.costs]
    ws.apply_table_edits('costs', cid, edited={1: {'low': 90, 'high': 30}})
    assert (ws.work.costs[1]['low'], ws.work.costs[1]['high']) == (30, 90)
    ws.set_stress(benefit=9, downside=-1)
    assert (ws.work.benefit_factor, ws.work.downside_factor) == (1.5, 0.0)


def test_deleting_the_focus_option_clears_the_focus():
    ws = Workspace()
    ws.select_option(ws.work.options[0]['id'])
    ws.apply_table_edits('options', [o['id'] for o in ws.work.options], deleted=[0])
    assert ws.work.selected_option is None


def test_overview_covers_every_area():
    rows = Workspace().overview()
    assert [r['Area'] for r in rows] == list(AREAS)
    assert rows[0]['Largest adverse gap'].startswith('Scrap rate')  # biggest by size, either direction


# ---------- save / load ----------
def test_save_and_load_round_trip():
    ws = Workspace()
    ws.open_area('Suppliers & Procurement')
    ws.apply_notes(parse_notes(EXAMPLE_NOTES))
    ws.apply_table_edits('options', [o['id'] for o in ws.work.options], deleted=[1])
    ws.select_option(ws.work.options[-1]['id'])
    ws.set_note('checked with buyer')
    ws.set_stress(0.8, 1.2)
    again = Workspace.from_json(ws.to_json())
    assert again.to_dict() == ws.to_dict()
    assert build_brief(again) == build_brief(ws)


def test_imports_a_single_case_into_the_open_area():
    case = {'challenge': 'Spec change', 'objective': 'Hold delivery', 'approach': 'Modify tooling',
          'concerns': ['Lead time'], 'selected_alternatives': ['Hybrid approach'],
          'costs': [{'name': 'Engineering', 'kind': 'Known', 'low': 20000, 'high': 20000}],
          'conditions': [{'dimension': 'Stakeholder', 'statement': 'Customer approves', 'status': 'Unresolved',
                          'critical': True, 'mitigation_action': 'Bench test'}]}
    ws = Workspace()
    ws.set_area('Clients & Demand')
    ws = Workspace.from_dict(json.loads(json.dumps(case)), into=ws)
    assert ws.area == 'Clients & Demand' and ws.work.problem == 'Spec change'
    assert ws.work.costs[-1]['low'] == 20  # dollars -> $k
    assert ws.work.conditions[-1]['action'] == 'Bench test'
    assert 'Hybrid approach' in [o['name'] for o in ws.work.options]


def test_rejects_unknown_files():
    with pytest.raises(ValueError):
        Workspace.from_dict({'case': 'Procurement'})  # unknown format


def test_autosave_survives_and_sets_damaged_files_aside(tmp_path, monkeypatch):
    monkeypatch.setenv('DECISION_SIM_HOME', str(tmp_path))
    ws = Workspace()
    ws.set_note('remember this', WORK_PHASES[0])
    assert storage.save(ws) is not None
    loaded, msg = storage.load()
    assert msg is None and loaded.to_dict() == ws.to_dict()
    storage.autosave_path().write_text('{ broken', encoding='utf-8')
    loaded, msg = storage.load()
    assert loaded is None and 'set aside' in msg
    assert any(p.name.startswith('autosave-damaged-') for p in tmp_path.iterdir())


# ---------- brief ----------
def test_brief_is_deterministic_short_and_names_blockers():
    text = build_brief(Workspace())
    assert text == build_brief(Workspace())
    assert brief_fits(text)[1]
    assert 'Blocked by:' in text and 'not a ranking' in text
    assert 'Not examined' in text  # skipped phases are reported, not inferred


def test_typeset_brief_states_the_same_facts_and_escapes_text():
    ws = Workspace()
    ws.set_frame(problem='Margin <squeeze> & FX')
    page = build_brief_html(ws, '1 January 2027')
    assert page.startswith('<!DOCTYPE html>') and '1 January 2027' in page
    assert 'Blocked by 1 critical condition' in page and 'Facts, not a ranking' in page
    assert 'Margin &lt;squeeze&gt; &amp; FX' in page and '<squeeze>' not in page
    assert 'Not examined' in page and 'does not decide' in page
    assert build_brief_html(ws, 'x') == build_brief_html(ws, 'x')  # deterministic
