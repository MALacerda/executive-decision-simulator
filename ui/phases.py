"""One function per phase. Each reads the workspace and wires widgets to it; none holds data.

Every screen opens the same way: a sentence that states the situation in figures,
then the working tables, then the notes for the brief.
"""
import pandas as pd
import streamlit as st

from simulator.catalog import (
    AREAS, COST_KINDS, DIMENSIONS, FUNDING_MODES, OVERVIEW, PHASES, SIGNAL_PROMPTS, STATUSES,
)

from .brief_panel import open_brief
from .charts import gap_chart, option_chart, show
from .state import bind, key, table, value, ws
from .style import dots, esc, gate_class, html_block, pill, usd

cc = st.column_config
NONE = 'None (compare all)'


def _plural(n, word, many=None):
    return f'{n} {word if n == 1 else (many or word + "s")}'


def _situation(markup, lede=None):
    html_block(f'<div class="situation">{markup}</div>' + (f'<p class="lede">{esc(lede)}</p>' if lede else ''))


def _section(title, lede=None):
    html_block(f'<p class="section">{esc(title)}</p>' + (f'<p class="lede">{esc(lede)}</p>' if lede else ''))


# ---------- 0. Overview ----------
BOARD = [2.2, 1.5, 2.6, 1.8, 0.9, 0.9]


def overview():
    w = ws()
    rows = w.overview()
    blocked = [r for r in rows if r['Conditions'].startswith('Blocked')]
    adverse = sum(int(r['Adverse signals'].split(' of ')[0]) for r in rows)
    measures = sum(int(r['Adverse signals'].split(' of ')[1]) for r in rows)
    if blocked:
        lead = (f'<span class="red">{len(blocked)} of {len(rows)} areas</span> are blocked by a critical '
                f'condition, and {adverse} of {measures} measures are behind plan.')
    else:
        lead = f'No area is blocked by a critical condition. {adverse} of {measures} measures are behind plan.'
    _situation(lead, 'Open an area to diagnose it, test options, check what must be true, cost it and '
                     'plan the actions. Each area keeps its own figures.')

    html_block('<div class="board-head" style="grid-template-columns:'
               + ' '.join(f'{x}fr' for x in BOARD) + '">'
               '<span>Area</span><span>Behind plan</span><span>Widest adverse gap</span>'
               '<span>Conditions</span><span>Actions set</span><span></span></div>')
    for r in rows:
        name = r['Area']
        signals = [m['signal'] for m in w.metric_rows(name)]
        headline, _, blockers = w.condition_status(name)
        gate = (pill(f'Blocked by {len(blockers)} critical', 'blocked') if blockers
                else pill(headline, gate_class(headline)))
        focus = r['Focus option']
        c = st.container(key=key('boardrow', name)).columns(BOARD, vertical_alignment='center', gap='small')
        c[0].markdown(f'<div class="area-name" title="{esc(AREAS[name]["question"])}">{esc(name)}</div>',
                      unsafe_allow_html=True)
        c[1].markdown(f'<div class="cell nowrap">{dots(signals)}{esc(r["Adverse signals"])}</div>',
                      unsafe_allow_html=True)
        c[2].markdown(f'<div class="cell">{esc(r["Largest adverse gap"])}'
                      + (f'<br><small>Focus: {esc(focus)}</small>' if focus != '-' else '') + '</div>',
                      unsafe_allow_html=True)
        c[3].markdown(gate, unsafe_allow_html=True)
        c[4].markdown(f'<div class="cell">{r["Open actions"]} of {len(w.open_conditions(name))}</div>',
                      unsafe_allow_html=True)
        c[5].button('Open', key=key('open', name), width='stretch',
                    help=f'Work on {name}', on_click=lambda a=name: ws().open_area(a))


# ---------- 1. Diagnose ----------
def _frame():
    w = ws()
    a = w.work
    with st.expander('The question: problem, result wanted, your thesis, concerns',
                     expanded=not (a.problem or a.objective), icon=':material/edit_note:'):
        c1, c2 = st.columns(2)
        for col, label, field in ((c1, 'Problem or change', 'problem'), (c1, 'Result you want', 'objective'),
                                  (c2, 'Your thesis (proposed approach)', 'approach')):
            k = key('frame', field, w.area)
            col.text_area(label, key=bind(k, getattr(a, field)), height=80,
                          on_change=lambda f=field, kk=k: ws().set_frame(**{f: value(kk)}))
        k = key('frame', 'concerns', w.area)
        c2.text_area('Concerns (one per line)', key=bind(k, '\n'.join(a.concerns)), height=80,
                     on_change=lambda kk=k: ws().set_frame(concerns=value(kk)))


def diagnose():
    w = ws()
    rows = w.metric_rows()
    adverse = [r for r in rows if r['signal'] == 'Adverse']
    worst = max(adverse, key=lambda r: abs(r['variance_pct'] or 0), default=None)
    if not rows:
        _situation('No measures yet. Add the figures you track in the table below.')
    elif worst:
        pct = (f", {abs(worst['variance_pct']):.1f}% worse than plan" if worst['variance_pct'] is not None
               else '')
        _situation(f'<strong>{len(adverse)} of {len(rows)}</strong> measures are behind plan. '
                   f'The widest gap is {esc(worst["name"])}{pct}.')
    else:
        _situation(f'All {len(rows)} measures are on or ahead of plan.')
    _frame()

    _section('Plan against actual', 'Edit any figure, or add your own measures in the empty last row.')
    table('metrics',
          [{'Measure': r['name'], 'Plan': r['expected'], 'Actual': r['actual'],
            'Higher is better': r['higher_is_better'], 'Gap': r['variance'],
            'Gap (%)': r['variance_pct'], 'Signal': r['signal']} for r in rows],
          {'Measure': 'name', 'Plan': 'expected', 'Actual': 'actual', 'Higher is better': 'higher_is_better'},
          ids=[r['id'] for r in rows], extra=['Gap', 'Gap (%)', 'Signal'],
          disabled=['Gap', 'Gap (%)', 'Signal'],
          column_config={'Measure': cc.TextColumn(width=196),
                         'Plan': cc.NumberColumn(width=72),
                         'Actual': cc.NumberColumn(width=72),
                         'Higher is better': cc.CheckboxColumn('Higher better', width=122),
                         'Gap': cc.NumberColumn(format='%+g', width=64),
                         'Gap (%)': cc.NumberColumn(format='%+.1f%%', width=76),
                         'Signal': cc.TextColumn(width=84)})

    if rows:
        _section('Where the gaps are')
        left, right = st.columns([1.7, 1], gap='large')
        show(gap_chart(rows), left)
        with right:
            focus = st.selectbox('Question a measure', [r['name'] for r in rows], key=key('probe', w.area))
            sig = next(r['signal'] for r in rows if r['name'] == focus)
            st.info(SIGNAL_PROMPTS[sig], icon=':material/help:')


# ---------- 2. Explore ----------
def _focus_selector(col):
    w = ws()
    names = {0: NONE, **{o['id']: o['name'] for o in w.work.options}}  # 0 = no focus (ids start at 1)
    k = key('focus', w.area)
    col.selectbox('Focus option (optional)', list(names), format_func=names.get,
                  key=bind(k, w.work.selected_option or 0),
                  on_change=lambda: ws().select_option(value(k) or None))


def explore():
    w = ws()
    a = w.work
    rows = w.option_rows()
    if rows:
        _situation(f'<strong>{_plural(len(rows), "option")}</strong> under test, with benefits at '
                   f'{a.benefit_factor:.0%} of plan and the downside at {a.downside_factor:.0%} of its estimate.',
                   'The figures below are facts under that stress test, not a ranking.')
    else:
        _situation('No options yet. Add the moves worth testing in the table below.')

    _section('Options', 'Figures in $k. Edit, add your own in the empty last row, or delete rows. '
                        'Funding is a label for discussion; it does not change the figures.')
    table('options',
          [{'Option': o['name'], 'Funding': o['funding'], 'Investment ($k)': o['investment'],
            'Benefit ($k)': o['benefit'], 'Downside ($k)': o['downside'], 'Months': o['months']}
           for o in a.options],
          {'Option': 'name', 'Funding': 'funding', 'Investment ($k)': 'investment',
           'Benefit ($k)': 'benefit', 'Downside ($k)': 'downside', 'Months': 'months'},
          ids=[o['id'] for o in a.options],
          column_config={'Option': cc.TextColumn(width=180),
                         'Funding': cc.SelectboxColumn(options=FUNDING_MODES, width=168),
                         'Investment ($k)': cc.NumberColumn('Invest', width=76, min_value=0),
                         'Benefit ($k)': cc.NumberColumn('Benefit', width=80, min_value=0),
                         'Downside ($k)': cc.NumberColumn('Downside', width=88, min_value=0),
                         'Months': cc.NumberColumn(width=76, min_value=0, step=1)})

    _section('Stress test', 'What if benefits come in lower, or the downside hits harder?')
    s0, s1, s2 = st.columns([1.1, 1, 1], gap='large')
    _focus_selector(s0)
    s1.slider('Benefit realised (%)', 0, 150, step=5, key=bind(key('sb', w.area), round(a.benefit_factor * 100)),
              on_change=lambda: ws().set_stress(benefit=value(key('sb', ws().area)) / 100))
    s2.slider('Downside severity (%)', 0, 200, step=10, key=bind(key('sd', w.area), round(a.downside_factor * 100)),
              on_change=lambda: ws().set_stress(downside=value(key('sd', ws().area)) / 100))

    if rows:
        _section('Upside against downside, after the stress test')
        show(option_chart(rows, a.selected_option))
        df = pd.DataFrame(rows).drop(columns='id')
        st.dataframe(df, hide_index=True, width='stretch',
                     column_config={c: cc.NumberColumn(c.replace(' ($k)', ''), format='$%.0fk')
                                    for c in df.columns if c.endswith('($k)')})


# ---------- 3. Reality Check ----------
def _gate():
    headline, detail, blockers = ws().condition_status()
    if blockers:
        items = ''.join(f'<li>{esc(c["statement"])} <small>({esc(c["status"].lower())})</small></li>'
                        for c in blockers)
        html_block(f'<div class="gate blocked"><b>Blocked by {_plural(len(blockers), "critical condition")}</b>'
                   f'<ul>{items}</ul></div>')
    elif headline == 'Open items':
        html_block(f'<div class="gate open"><p><b>Open items.</b> {esc(detail)}</p></div>')
    elif headline.startswith('All'):
        html_block(f'<div class="gate clear"><p><b>{esc(headline)}.</b> This describes the conditions you '
                   'stated; the decision stays yours.</p></div>')
    else:
        html_block(f'<div class="gate"><p>{esc(detail)}</p></div>')


def reality_check():
    w = ws()
    conds = w.work.conditions
    headline, _, blockers = w.condition_status()
    supported = sum(1 for c in conds if c['status'] == 'Supported')
    if conds:
        crit = f', <span class="red">{len(blockers)} critical still open</span>' if blockers else ''
        _situation(f'<strong>{supported} of {len(conds)}</strong> conditions are supported{crit}.',
                   'Internal, external (suppliers, market, banks) and stakeholder (clients, staff) conditions. '
                   'Mark as Critical anything that sinks the plan if it fails.')
    else:
        _situation('No conditions yet. Write down what must be true for the plan to work.')
    _gate()
    table('conditions',
          [{'Type': c['dimension'], 'What must be true': c['statement'], 'Status': c['status'],
            'Critical': c['critical']} for c in conds],
          {'Type': 'dimension', 'What must be true': 'statement', 'Status': 'status', 'Critical': 'critical'},
          ids=[c['id'] for c in conds],
          column_config={'Type': cc.SelectboxColumn(options=DIMENSIONS, width=112),
                         'What must be true': cc.TextColumn(width=380),
                         'Status': cc.SelectboxColumn(options=STATUSES, width=110),
                         'Critical': cc.CheckboxColumn(width=82)})


# ---------- 4. Costs ----------
def _exposure(known, low, high, qual):
    total = max(known + high, 1e-9)
    k, lo, hi = 100 * known / total, 100 * low / total, 100 * (high - low) / total
    html_block(
        '<div class="exposure"><div class="figs">'
        f'<div><small>Known (committed or quoted)</small><div class="n">{usd(known)}</div></div>'
        f'<div><small>Estimated range</small><div class="n">{usd(low)}–{usd(high)}</div></div>'
        f'<div><small>Not yet in dollars</small><div class="n">{len(qual)}</div></div></div>'
        f'<div class="bar"><span class="k" style="left:0;width:{k:.2f}%"></span>'
        f'<span class="lo" style="left:{k:.2f}%;width:{lo:.2f}%"></span>'
        f'<span class="hi" style="left:{k + lo:.2f}%;width:{hi:.2f}%"></span></div>'
        '<div class="legend"><span><i style="background:#1B2A4A"></i>Known</span>'
        '<span><i style="background:#6F7E99"></i>Estimated, low end</span>'
        '<span><i style="background:#C3CBD8"></i>Up to the high end</span>'
        f'<span>Worst case {usd(known + high)}</span></div></div>')


def costs():
    w = ws()
    known, low, high, qual = w.cost_summary()
    q = f', and {_plural(len(qual), "cost")} not yet in dollars' if qual else ''
    _situation(f'<strong>{usd(known)}</strong> is committed. Another {usd(low)} to {usd(high)} is estimated{q}.')
    _exposure(known, low, high, qual)
    if qual:
        html_block(f'<p class="lede" style="margin-top:.6rem">Not yet in dollars: {esc(", ".join(qual))}</p>')
    focus = w.selected_row()
    if focus:
        html_block(f'<p class="lede">For comparison, the focus option <b>{esc(focus["Option"])}</b> assumes an '
                   f'investment of {usd(focus["Investment ($k)"])}.</p>')

    _section('Cost items', 'Known = committed or quoted. Estimated = a low–high range. '
                           'Qualitative = real but not in dollars yet. Figures in $k.')
    items = w.work.costs
    table('costs',
          [{'Item': c['name'], 'Certainty': c['kind'], 'Low / amount ($k)': c['low'], 'High ($k)': c['high']}
           for c in items],
          {'Item': 'name', 'Certainty': 'kind', 'Low / amount ($k)': 'low', 'High ($k)': 'high'},
          ids=[c['id'] for c in items],
          column_config={'Item': cc.TextColumn(width=290),
                         'Certainty': cc.SelectboxColumn(options=COST_KINDS, width=120),
                         'Low / amount ($k)': cc.NumberColumn('Low or amount', width=130, min_value=0),
                         'High ($k)': cc.NumberColumn('High', width=100, min_value=0)})


# ---------- 5. Act ----------
def act():
    w = ws()
    open_c = w.open_conditions()
    owned = sum(1 for c in open_c if c['owner'] and c['action'])
    if not open_c:
        _situation('Nothing is open. Every condition is marked Supported.')
        _gate()
        return
    _situation(f'<strong>{_plural(len(open_c), "open condition")}</strong>, {owned} with an action and an owner.',
               'One concrete move per open condition: the action, an owner, a date. '
               'Set Status to Supported when it is resolved.')
    _gate()
    table('conditions',
          [{'Condition': ('⚑ ' if c['critical'] else '') + c['statement'], 'Status': c['status'],
            'Action': c['action'], 'Owner': c['owner'], 'Due': c['due']} for c in open_c],
          {'Status': 'status', 'Action': 'action', 'Owner': 'owner', 'Due': 'due'},
          ids=[c['id'] for c in open_c], name='actions', dynamic=False, disabled=['Condition'],
          column_config={'Condition': cc.TextColumn(width=262),
                         'Status': cc.SelectboxColumn(options=STATUSES, width=100),
                         'Action': cc.TextColumn(width=178),
                         'Owner': cc.TextColumn(width=80), 'Due': cc.TextColumn(width=70)})
    html_block('<p class="lede" style="margin-top:.4rem">⚑ marks a critical condition.</p>')


PHASE_VIEWS = dict(zip(PHASES, (overview, diagnose, explore, reality_check, costs, act)))


# ---------- notes + navigation under every phase ----------
def render_phase():
    w = ws()
    PHASE_VIEWS[w.phase]()
    if w.phase != OVERVIEW:
        _section(f'Your notes for {w.phase[3:]}')
        k = key('note', w.area, w.phase)
        st.text_area(f'Your notes for {w.phase}', height=90, key=bind(k, w.note()),
                     on_change=lambda: ws().set_note(value(k)), label_visibility='collapsed',
                     placeholder='Key takeaways for the brief…')
    st.write('')
    ix = PHASES.index(w.phase)
    b1, b2, b3 = st.columns([1, 1.3, 1])
    b1.button('Previous', icon=':material/arrow_back:', disabled=ix == 0, width='stretch',
              on_click=lambda: ws().step_phase(-1))
    if b2.button('Open the brief', icon=':material/description:', type='primary', width='stretch',
                 key='brief_footer'):
        open_brief()
    b3.button('Next', icon=':material/arrow_forward:', disabled=ix == len(PHASES) - 1,
              width='stretch', on_click=lambda: ws().step_phase(1))
