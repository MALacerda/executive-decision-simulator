"""Charts. Each answers one question; colour only marks adverse vs favourable."""
import altair as alt
import pandas as pd
import streamlit as st

from .style import ADVERSE, FAVOURABLE, INK, MUTED, NEUTRAL, RULE, SANS

FONT = SANS.split(',')[0].strip("'")


def _style(chart):
    return (chart.configure(font=FONT, background='transparent')
            .configure_view(stroke=None)
            .configure_axis(labelColor=MUTED, titleColor=MUTED, labelFontSize=12, titleFontSize=12,
                            titleFontWeight='normal', gridColor='#E6EAF0', domainColor=RULE, tickColor=RULE)
            .configure_legend(labelColor=MUTED, labelFontSize=12, title=None, orient='bottom', symbolType='square'))


def gap_chart(rows):
    """Each measure's gap to plan, in %. Bars point the way the number moved; colour says good or bad."""
    data = pd.DataFrame([{
        'Measure': r['name'], 'Gap': r['variance_pct'] if r['variance_pct'] is not None else 0.0,
        'Signal': r['signal'],
        'Label': f"{r['variance_pct']:+.1f}%" if r['variance_pct'] is not None else f"{r['variance']:+g}",
    } for r in rows])
    order = list(data.reindex(data['Gap'].abs().sort_values(ascending=False).index)['Measure'])
    color = alt.Color('Signal:N', legend=None,
                      scale=alt.Scale(domain=['Adverse', 'Favorable', 'On target'],
                                      range=[ADVERSE, FAVOURABLE, NEUTRAL]))
    y = alt.Y('Measure:N', sort=order, title=None, axis=alt.Axis(labelLimit=220, ticks=False, domain=False))
    span = max(10.0, float(data['Gap'].abs().max()) * 1.35)
    base = alt.Chart(data).encode(y=y)
    bars = base.mark_bar(height=16).encode(
        x=alt.X('Gap:Q', title='Gap to plan (%)', scale=alt.Scale(domain=[-span, span]),
                axis=alt.Axis(labelExpr="(datum.value > 0 ? '+' : '') + datum.value + '%'", tickCount=5)),
        color=color, tooltip=['Measure', 'Signal', 'Label'])
    pos = base.transform_filter('datum.Gap >= 0').mark_text(align='left', dx=5, fontSize=12, color=INK) \
        .encode(x='Gap:Q', text='Label:N')
    neg = base.transform_filter('datum.Gap < 0').mark_text(align='right', dx=-5, fontSize=12, color=INK) \
        .encode(x='Gap:Q', text='Label:N')
    zero = alt.Chart(pd.DataFrame({'x': [0]})).mark_rule(color=INK, strokeWidth=1).encode(x='x:Q')
    return _style((bars + pos + neg + zero).properties(height=36 * len(data) + 40))


def option_chart(rows, focus_id=None):
    """Upside against downside per option, after the stress test. Downside to the left, upside to the right."""
    recs = []
    for r in rows:
        dim = focus_id is not None and r['id'] != focus_id
        recs.append({'Option': r['Option'], 'Measure': 'Downside', 'Value': -r['Downside ($k)'],
                     'Label': f"${r['Downside ($k)']:,.0f}k", 'Dim': dim})
        recs.append({'Option': r['Option'], 'Measure': 'Net upside', 'Value': r['Net upside ($k)'],
                     'Label': f"${r['Net upside ($k)']:,.0f}k", 'Dim': dim})
    data = pd.DataFrame(recs)
    span = max(10.0, float(data['Value'].abs().max()) * 1.3)
    y = alt.Y('Option:N', sort=[r['Option'] for r in rows], title=None,
              axis=alt.Axis(labelLimit=220, ticks=False, domain=False))
    base = alt.Chart(data).encode(y=y)
    bars = base.mark_bar(height=18).encode(
        x=alt.X('Value:Q', title='Downside  ←  $k  →  Net upside', scale=alt.Scale(domain=[-span, span]),
                axis=alt.Axis(labelExpr='abs(datum.value)', tickCount=8)),
        color=alt.Color('Measure:N', scale=alt.Scale(domain=['Downside', 'Net upside'],
                                                     range=[ADVERSE, FAVOURABLE])),
        opacity=alt.condition('datum.Dim', alt.value(0.28), alt.value(1)),
        tooltip=['Option', 'Measure', 'Label'])
    pos = base.transform_filter('datum.Value >= 0').mark_text(align='left', dx=5, fontSize=12, color=INK) \
        .encode(x='Value:Q', text='Label:N')
    neg = base.transform_filter('datum.Value < 0').mark_text(align='right', dx=-5, fontSize=12, color=INK) \
        .encode(x='Value:Q', text='Label:N')
    zero = alt.Chart(pd.DataFrame({'x': [0]})).mark_rule(color=INK).encode(x='x:Q')
    return _style((bars + pos + neg + zero).properties(height=44 * len(rows) + 50))


def show(chart, where=None):
    """Draw full width on any Streamlit from 1.50 on (the argument name changed in later versions)."""
    where = where or st
    try:
        where.altair_chart(chart, width='stretch')
    except TypeError:
        where.altair_chart(chart, use_container_width=True)
