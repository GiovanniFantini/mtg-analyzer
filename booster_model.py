"""Compile independent MTGJSON sheet substitutions into version 1 recipes."""
from collections import Counter, defaultdict
from fractions import Fraction
import hashlib
import itertools


def compile_model(model, ids, size, source, date):
    rows = model['boosters']
    total = model['boostersTotalWeight']
    if not rows or sum(r['weight'] for r in rows) != total or any(
            r['weight'] <= 0 or sum(r['contents'].values()) != size for r in rows):
        raise ValueError('Invalid booster weights or pack size')
    base = Counter(rows[0]['contents'])
    choices = defaultdict(Counter)
    observed = Counter()
    for row in rows:
        contents = Counter(row['contents'])
        minus, plus = base - contents, contents - base
        if any(v != 1 for v in [*minus.values(), *plus.values()]):
            raise ValueError('Only single replacements are supported')
        # A sheet in the base configuration must have an unambiguous alternative.
        for src in minus:
            alternatives = {next(iter(Counter(r['contents'])-base)) for r in rows
                            if base-Counter(r['contents']) == Counter({src:1})}
            if len(alternatives) != 1 or not alternatives <= plus.keys():
                raise ValueError('Ambiguous sheet substitution')
            choices[src][next(iter(alternatives))] += row['weight']
        observed[tuple(sorted(contents.items()))] += row['weight']
    expected = Counter()
    for subset in itertools.product((False,True),repeat=len(choices)):
        prob = Fraction(1)
        contents = base.copy()
        for (src, options), replace in zip(choices.items(),subset):
            (dest, weight), = options.items()
            prob *= Fraction(weight if replace else total-weight,total)
            if replace:
                contents[src] -= 1
                contents[dest] += 1
        expected[tuple(sorted((k,v) for k,v in contents.items() if v))] += prob*total
    if expected != observed:
        raise ValueError('Correlated sheets cannot be factored into this recipe')

    groups, recipe = {}, []
    def branches(name, multiple=False):
        sheet = model['sheets'][name]
        weights = sheet['cards']
        if sum(weights.values()) != sheet['totalWeight'] or min(weights.values()) <= 0:
            raise ValueError('Invalid sheet '+name)
        # For repeated draws, nested groups keep even a singleton treatment
        # drawable without exhausting a branch after the first selection.
        result = []
        previous = 0
        for weight in sorted(set(weights.values())):
            group = name+'-'+str(weight)
            members = [ids[k] for k,w in weights.items() if w==weight or multiple and w>weight]
            groups[group] = members
            mass = len(members)*(weight-previous)
            result.append(dict(group=group, weight=mass/sheet['totalWeight'], foil=sheet['foil']))
            if multiple:
                previous = weight
        return result
    for name,count in base.items():
        recipe.append(dict(op='draw',id=name,count=count,unique=count>1,branches=branches(name,count>1)))
        if name in choices:
            (dest,weight), = choices[name].items()
            recipe.append(dict(op='replace',id=dest,target=name,chance=weight/total,branches=branches(dest)))
    active = set(itertools.chain.from_iterable(groups.values()))
    if active != set(ids.values()) or len(active)!=len(ids):
        raise ValueError('Missing or ambiguous active printing')
    return dict(schemaVersion=1,verified=date,source=source,model='MTGJSON',
                printingCoverage=dict(count=len(active),sha256=hashlib.sha256('\n'.join(sorted(active)).encode()).hexdigest()),
                verificationScope='Pesi e stampe del modello di simulazione, senza certificazione industriale.',
                groups=groups,recipe=recipe)
