"""Validation of optional, independent statistical provider snapshots."""
import math
from datetime import date
from urllib.parse import urlsplit


def validate_external_statistics(statistics, catalog):
    for kind in ('draft','sealed'):
        validate_provider_snapshots(statistics.get(kind) or {},catalog,kind)


def compare_counts(big, small, key, label):
    n, wins = big.get('games'), big.get('wins')
    m, won = small.get('games'), small.get('wins')
    games_known = type(n) is int and type(m) is int
    wins_known = type(wins) is int and type(won) is int
    if ((games_known and m > n) or (wins_known and won > wins)
            or (type(n) is int and type(won) is int and won > n)
            or (games_known and wins_known and m - won > n - wins)):
        raise ValueError(f'{key}: sottocampione incoerente ({label})')


def validate_subset(parent, child, key):
    """Compare like-for-like counts only where the parent publishes them."""
    compare_counts({**parent.get('derivation', {}), **parent}, child, key, 'coorte')
    rows = {r['catalogId']: r['metrics'] for r in parent['cards']}
    for row in child['cards']:
        identity = row['catalogId']
        if identity in rows:
            compare_counts(rows[identity], row['metrics'], key, identity)


def validate_context_totals(snapshot, key):
    """main_colors partitions a cohort. Published contexts may be partial."""
    contexts = snapshot.get('colorContexts', {})
    if not contexts:
        return
    combined = {'games': 0, 'wins': 0}
    counts = {}
    for context in contexts.values():
        for field in combined:
            combined[field] += context[field]
        for row in context['cards']:
            metrics = row['metrics']
            total = counts.setdefault(row['catalogId'], {})
            for field in ('games', 'wins'):
                if type(metrics.get(field)) is int:
                    total[field] = total.get(field, 0) + metrics[field]
            if type(metrics.get('games')) is int and type(metrics.get('wins')) is int:
                total['losses'] = total.get('losses', 0) + metrics['games'] - metrics['wins']
    # Partial rows give independent lower bounds. Never subtract wins
    # from games summed over a different set of published observations.
    for row in snapshot['cards']:
        metrics = row['metrics']
        total = counts.get(row['catalogId'], {})
        identity = row['catalogId']
        compare_counts(metrics, {'games': total.get('games')}, key, identity)
        compare_counts(metrics, {'wins': total.get('wins')}, key, identity)
        if type(metrics.get('games')) is int and type(metrics.get('wins')) is int:
            if total.get('losses', 0) > metrics['games'] - metrics['wins']:
                raise ValueError(f'{key}: sottocampione incoerente ({identity})')
    compare_counts({**snapshot.get('derivation', {}), **snapshot}, combined, key, 'coorte')


def validate_provider_snapshots(statistics, catalog, kind):
    sources = statistics.get('externalSources', {})
    def fail(message):
        raise ValueError('statistics.'+kind+'.externalSources: ' + message)
    if not isinstance(sources, dict):
        fail('deve essere un oggetto')
    by_id = {card['id']: card for card in catalog}
    for key, snapshot in sources.items():
        if not isinstance(snapshot, dict) or snapshot.get('schemaVersion') != 1:
            fail(key + ': versione snapshot non supportata')
        for field in ('provider', 'url', 'retrieved', 'rateUnit', 'filters', 'metrics', 'cards'):
            if field not in snapshot:
                fail(key + ': manca ' + field)
        try:
            date.fromisoformat(snapshot['retrieved'])
        except (ValueError, TypeError):
            fail(key + ': data non valida')
        if not isinstance(snapshot['provider'], str) or not snapshot['provider'].strip():
            fail(key + ': provider non valido')
        if not isinstance(snapshot['url'], str) or urlsplit(snapshot['url']).scheme != 'https':
            fail(key + ': URL non valido')
        if snapshot['rateUnit'] != 'percent' or not isinstance(snapshot['filters'], dict):
            fail(key + ': unità o filtri non validi')
        eligibility = snapshot.get('assessmentEligibility')
        if 'assessmentEligibility' in snapshot and (not isinstance(eligibility, dict)
                or eligibility.get('status') not in ('eligible', 'experimental_only')
                or not isinstance(eligibility.get('reason'), str) or not eligibility['reason'].strip()):
            fail(key + ': idoneità alle valutazioni non valida')
        metrics = snapshot['metrics']
        if not isinstance(metrics, dict) or not metrics:
            fail(key + ': metriche mancanti')
        for metric, definition in metrics.items():
            if not isinstance(definition, dict) or definition.get('status') not in ('public', 'locked', 'suspect') or definition.get('unit') not in ('percent', 'pick', 'games') or not isinstance(definition.get('label'), str):
                fail(key + ': definizione metrica non valida: ' + metric)
        if not isinstance(snapshot['cards'], list):
            fail(key + ': cards non valido')
        totals = {**snapshot.get('derivation', {}), **snapshot}
        for field in ('games', 'wins'):
            if field in totals and (type(totals[field]) is not int or totals[field] < 0):
                fail(key + ': totale non valido: ' + field)
        if 'games' in totals and totals.get('wins', 0) > totals['games']:
            fail(key + ': vittorie superiori al campione')
        seen = set()
        for row in snapshot['cards']:
            if not isinstance(row, dict) or row.get('catalogId') not in by_id:
                fail(key + ': carta sconosciuta')
            identity = row['catalogId']
            if identity in seen:
                fail(key + ': carta duplicata: ' + identity)
            seen.add(identity)
            card = by_id[identity]
            if row.get('name') not in (card['name'], card.get('full')):
                fail(key + ': nome incoerente: ' + identity)
            values = row.get('metrics')
            if not isinstance(values, dict) or set(values) != set(metrics):
                fail(key + ': metriche incomplete: ' + identity)
            for metric, value in values.items():
                definition = metrics[metric]
                if definition['status'] == 'locked' and value is not None:
                    fail(key + ': metrica bloccata valorizzata: ' + metric)
                if value is None:
                    continue
                if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                    fail(key + ': valore non valido: ' + metric)
                if definition['unit'] == 'percent' and value > 100:
                    fail(key + ': percentuale fuori scala: ' + metric)
                if definition['unit'] == 'games' and type(value) is not int:
                    fail(key + ': numero partite non intero')
            n, wins = values.get('games'), values.get('wins')
            if type(n) is int and type(wins) is int and wins > n:
                fail(key + ': vittorie superiori al campione')
            compare_counts(totals, values, key, identity)
        if not isinstance(snapshot.get('colorContexts', {}), dict):
            fail(key + ': contesti colori non validi')
        contexts = set()
        for lane, context in snapshot.get('colorContexts', {}).items():
            if (not isinstance(lane, str) or not lane or any(c not in 'WUBRG' for c in lane)
                    or len(set(lane)) != len(lane) or not isinstance(context, dict)
                    or type(context.get('games')) is not int or type(context.get('wins')) is not int
                    or not 0 <= context['wins'] <= context['games'] or not isinstance(context.get('cards'), list)):
                fail(key + ': contesto colori non valido')
            if frozenset(lane) in contexts:
                fail(key + ': contesto colori duplicato: ' + lane)
            contexts.add(frozenset(lane))
            nested = {**snapshot, **context}
            nested.pop('colorContexts', None)
            nested.pop('gameOne', None)
            validate_provider_snapshots({'externalSources': {key + ':' + lane: nested}}, catalog, kind)
            validate_subset(snapshot, context, key + ':' + lane)
        validate_context_totals(snapshot, key)
        if 'gameOne' in snapshot:
            first = snapshot['gameOne']
            if (not isinstance(first, dict) or type(first.get('games')) is not int or type(first.get('wins')) is not int
                    or not 0 <= first['wins'] <= first['games'] or not isinstance(first.get('cards'), list)):
                fail(key + ': campione prima partita non valido')
            nested = {**snapshot, **first, 'colorContexts': first.get('colorContexts', {})}
            nested.pop('gameOne', None)
            validate_provider_snapshots({'externalSources': {key + ':game-one': nested}}, catalog, kind)
            validate_subset(snapshot, first, key + ':game-one')
            by_colors = {frozenset(k): v for k, v in snapshot.get('colorContexts', {}).items()}
            for lane, context in first.get('colorContexts', {}).items():
                if frozenset(lane) in by_colors:
                    validate_subset(by_colors[frozenset(lane)], context, key + ':game-one:' + lane)
