"""Pure, deterministic calculations. No screens, no saved state.

Same inputs -> same outputs, always. Nothing here ranks options or tells the
executive what to do: it measures, flags what is still open, and stops there.
"""
import re

from .catalog import (
    ADVERSE, CHALLENGED, COST_KINDS, DIMENSIONS, ESTIMATED, FAVORABLE, FUNDING_MODES, KNOWN,
    ON_TARGET, QUALITATIVE, READING_WPM, STATUSES, SUPPORTED, UNRESOLVED,
)


# ---------- diagnose ----------
def variance(expected, actual, higher_is_better=True):
    delta = actual - expected
    if abs(delta) < 1e-9:
        signal = ON_TARGET
    elif (delta > 0) == higher_is_better:
        signal = FAVORABLE
    else:
        signal = ADVERSE
    pct = round(100 * delta / abs(expected), 1) if expected else None  # no % against a zero plan
    return {'variance': round(delta, 2), 'variance_pct': pct, 'signal': signal}


def metric_rows(metrics):
    rows = []
    for m in metrics:
        v = variance(m['expected'], m['actual'], m['higher_is_better'])
        rows.append({**m, **v})
    return rows


# ---------- explore ----------
def option_rows(options, benefit_factor=1.0, downside_factor=1.0):
    """Options under a stress scenario. Facts only - no score, no ranking."""
    rows = []
    for o in options:
        benefit = round(o['benefit'] * benefit_factor, 1)
        rows.append({
            'id': o['id'],
            'Option': o['name'],
            'Funding': o['funding'],
            'Investment ($k)': o['investment'],
            'Benefit ($k)': benefit,
            'Net upside ($k)': round(benefit - o['investment'], 1),
            'Downside ($k)': round(o['downside'] * downside_factor, 1),
            'Months': o['months'],
        })
    return rows


# ---------- reality check ----------
def condition_status(conditions):
    """Where the conditions stand. Describes; does not decide.

    Returns (headline, detail, blockers) where blockers are critical conditions
    that are not yet supported.
    """
    if not conditions:
        return 'No conditions recorded', 'Add what must be true for the plan to work.', []
    blockers = [c for c in conditions if c['critical'] and c['status'] != SUPPORTED]
    challenged = [c for c in conditions if c['status'] == CHALLENGED and not c['critical']]
    unresolved = [c for c in conditions if c['status'] == UNRESOLVED and not c['critical']]
    if blockers:
        detail = '; '.join(f"{c['statement']} ({c['status'].lower()})" for c in blockers)
        return 'Blocked', f'Blocked by: {detail}', blockers
    if challenged or unresolved:
        return 'Open items', (f'{len(unresolved)} unresolved, {len(challenged)} challenged '
                              '- none marked critical'), []
    return 'All stated conditions supported', 'Every condition you listed is marked Supported.', []


# ---------- costs ----------
def cost_summary(costs):
    """(known total, estimated low, estimated high, names not quantified)"""
    known = sum(c['low'] or 0 for c in costs if c['kind'] == KNOWN)
    low = sum(c['low'] or 0 for c in costs if c['kind'] == ESTIMATED)
    high = sum(c['high'] if c['high'] is not None else (c['low'] or 0)
               for c in costs if c['kind'] == ESTIMATED)
    qualitative = [c['name'] for c in costs if c['kind'] == QUALITATIVE]
    return known, low, high, qualitative


def reading_minutes(text):
    return len(text.split()) / READING_WPM


# ---------- scratch pad ----------
_PREFIXES = {
    'problem': ('problem', 'issue', 'challenge'),
    'objective': ('objective', 'goal', 'result'),
    'approach': ('approach', 'thesis', 'idea', 'solution'),
    'concerns': ('concern', 'concerns', 'risk', 'risks'),
    'metric': ('metric',),
    'option': ('option',),
    'condition': ('condition',),
    'cost': ('cost',),
}
def _num(text):
    return float(text.replace(',', '.'))


def _split_parts(text):
    return [p.strip() for p in text.split('|')]


def parse_notes(text):
    """Turn prefixed note lines into model items. Lines it can't read are listed, never guessed.

    Recognised lines (prefix is case-insensitive, money in $k):
      Problem: / Objective: / Approach: / Concerns: a; b
      Metric: name | expected | actual | higher or lower
      Option: name | investment | benefit | downside | months | funding (optional)
      Condition [Internal|External|Stakeholder] (Critical) (Supported|Unresolved|Challenged): statement
      Cost: name | known | 20     Cost: name | estimated | 40-60     Cost: name | qualitative
    """
    out = {'problem': None, 'objective': None, 'approach': None, 'concerns': [],
           'metrics': [], 'options': [], 'conditions': [], 'costs': [], 'unread': []}
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        head, sep, body = line.partition(':')
        word = re.sub(r'[\[(].*', '', head).strip().lower()
        kind = next((k for k, words in _PREFIXES.items() if word in words), None) if sep else None
        body = body.strip()
        try:
            item = _parse_item(kind, head.lower(), body) if kind and body else None
        except (ValueError, IndexError):
            item = None
        if item is None:
            out['unread'].append(line)
        elif kind in ('problem', 'objective', 'approach'):
            out[kind] = item
        elif kind == 'concerns':
            out['concerns'] += item
        else:
            out[kind + 's'].append(item)
    return out


def _parse_item(kind, head, body):
    if kind in ('problem', 'objective', 'approach'):
        return body
    if kind == 'concerns':
        return [x.strip(' .-') for x in re.split(r'[;•]', body) if x.strip(' .-')]
    if kind == 'metric':
        p = _split_parts(body)
        lower = len(p) > 3 and p[3].lower().startswith('lower')
        return dict(name=p[0], expected=_num(p[1]), actual=_num(p[2]), higher_is_better=not lower)
    if kind == 'option':
        p = _split_parts(body)
        funding = next((f for f in FUNDING_MODES if len(p) > 5 and f.lower() == p[5].lower()), FUNDING_MODES[0])
        return dict(name=p[0], investment=_num(p[1]), benefit=_num(p[2]), downside=_num(p[3]),
                    months=int(_num(p[4])), funding=funding)
    if kind == 'condition':
        tags = re.findall(r'[\[(]([^\])]+)[\])]', head)
        tags = [t.strip().lower() for t in tags]
        dimension = next((d for d in DIMENSIONS if d.lower() in tags), 'Internal')
        status = next((s for s in STATUSES if s.lower() in tags), UNRESOLVED)
        return dict(dimension=dimension, statement=body, status=status, critical='critical' in tags,
                    action='', owner='', due='')
    if kind == 'cost':
        p = _split_parts(body)
        ck = next((k for k in COST_KINDS if k.lower() == p[1].lower()), None)
        if ck is None:
            raise ValueError(f'unknown certainty: {p[1]}')
        if ck == QUALITATIVE:
            return dict(name=p[0], kind=ck, low=None, high=None)
        nums = [_num(x) for x in re.findall(r'\d+(?:[.,]\d+)?', p[2])]  # "40-60" is a range, not -60
        if not nums:
            raise ValueError('cost has no amount')
        low, high = (nums[0], nums[-1]) if ck == ESTIMATED else (nums[0], nums[0])
        return dict(name=p[0], kind=ck, low=min(low, high), high=max(low, high))
    return None
