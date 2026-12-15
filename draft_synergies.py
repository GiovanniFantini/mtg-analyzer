"""Compile an event's finite, reviewed interaction catalogue into v4 descriptors."""
import hashlib
import json
import re


def fingerprint(cards):
    # Include every active printing, including those outside the studied mechanics.
    rows = sorted((c['id'], c['name'], c['type'], c.get('cost'), c.get('oracle'),
                   sorted(c['colors']), c.get('land'), c.get('basic')) for c in cards)
    return hashlib.sha256(json.dumps(rows, ensure_ascii=True).encode()).hexdigest()


def validate_study(study):
    def require(ok):
        if not ok:
            raise ValueError('botPolicy: studio delle sinergie non valido')
    require(isinstance(study, dict) and study.get('version') == 1)
    require(isinstance(study.get('catalogHash'), str) and re.fullmatch('[a-f0-9]{64}', study['catalogHash']))
    require(isinstance(study.get('source'), str) and study['source'].startswith('https://'))
    require(isinstance(study.get('date'), str) and study['date'])
    axes = study.get('axes')
    require(isinstance(axes, list) and axes)
    seen = set()
    for axis in axes:
        require(isinstance(axis, dict) and isinstance(axis.get('id'), str)
                and re.fullmatch('[a-z][a-z0-9-]*', axis['id']) and axis['id'] not in seen)
        seen.add(axis['id'])
        require(isinstance(axis.get('effect'), str) and axis['effect'].strip())
        for role in ('enablers', 'payoffs'):
            names = axis.get(role)
            require(isinstance(names, list) and names and all(isinstance(n, str) and n.strip() for n in names)
                    and len(names) == len(set(names)))


def fits(symbols, lane):
    """Same payable branches as needs() in draft-policy.js."""
    for symbol in symbols:
        parts = symbol.split('/')
        if 'P' in parts or any(part.isdecimal() for part in parts):
            continue
        choices = set(parts) & set('WUBRGC')
        if choices and choices.isdisjoint(set(lane) | {'C'}):
            return False
    return True


def compile_study(study, active, plans, deck_size, profiles=None):
    """No bonuses if even one endpoint no longer belongs to the reviewed pool."""
    if not plans or fingerprint(active) != study['catalogHash']:
        return None
    cards = {c['name']: c for c in active if not c.get('land') and not c.get('basic')}
    if profiles is None:
        from bot_profiles import describe
        profiles = {c['id']: describe(c) for c in active}
    lanes = {lane: {name for name, card in cards.items() if fits(profiles[card['id']]['symbols'], lane)}
             for lane in plans}
    provenance = {k: study[k] for k in ('date', 'source', 'catalogHash', 'version')}
    states = {k: {'provenance': provenance, 'status': 'not_applicable', 'relations': []} for k in lanes}
    traits = {name: {'enablers': {}, 'payoffs': {}} for name in cards}
    relations = []
    for axis in study['axes']:
        key = axis['id']
        sources, benefits = set(axis['enablers']), set(axis['payoffs'])
        if not (sources | benefits) <= cards.keys():
            return None
        density = []
        for lane, names in lanes.items():
            support, reward = sources & names, benefits & names
            if not support or not reward or len(support | reward) < 2:
                continue
            states[lane]['status'] = 'supported'
            states[lane]['relations'].append(key)
            density.append((len(support) / len(names), len(reward) / len(names)))
        if not density:
            return None
        # Neutral reference: equal weight per eligible plan and distinct spell,
        # only the other nonland slots. Not an observed deck or a reviewer claim.
        slots = max(1, round(deck_size * .575) - 1)
        support, reward = (round(slots * sum(part) / len(density), 4) for part in zip(*density))
        relations.append({'id': key, 'referenceSupport': support, 'referencePayoffs': reward,
                          'threshold': 0, 'saturation': max(3, 2 * support), 'strength': .45,
                          'effect': axis['effect']})
        for name in sources:
            traits[name]['enablers'][key] = 1
        for name in benefits:
            traits[name]['payoffs'][key] = 1
    overrides = {}
    for c in active:
        roles = traits.get(c['name'], {'enablers': {}, 'payoffs': {}})
        overrides[c['id']] = {
            'synergy': {**roles, 'status': 'supported' if any(roles.values()) else 'not_applicable'},
            'reference': {'status': 'supported', 'context': 'Densità neutra delle carte distinte nei piani compatibili.'},
        }
    return relations, states, overrides
