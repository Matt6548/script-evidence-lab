"""Post-score audit. No threshold selection, alternate deployment rule or gate."""
from collections import Counter
from cohort import ROOT, GROUPS, rows, save
from core import corpus
from report import admits, NEG, SINGLE


def audit():
    model = corpus('la')
    label = {k: v['group'] for k, v in model.rows.items()}
    output = dict(scope='exploratory only', reference=Counter(label.values()))
    trials = rows(ROOT/'results/text.jsonl')
    for g in GROUPS:
        subset = [x for x in trials if x['group'] == g]
        votes = Counter(sum(label[k] == g for k in x['top']) for x in subset)
        first = [label[x['top'][0]] == g for x in subset]
        majority = [x['fusion'] == g for x in subset]
        output[g] = dict(n=len(subset), correct_neighbors_out_of_five=dict(sorted(votes.items())),
                         fused_first=sum(first), fused_vote=sum(majority),
                         lost=sum(a and not b for a, b in zip(first, majority)),
                         gained=sum(b and not a for a, b in zip(first, majority)))
    outputs = rows(ROOT/'results/visual.jsonl')
    output['false_admissions'] = [
        dict(method=m, kind=x['kind'], fold=x['fold'], source=x['object'], match=x[m]['best'])
        for x in outputs if x['kind'] in NEG for m in SINGLE if admits(x[m])]
    output['cross_photo_modes'] = {
        kind: Counter(('both' if admits(x['pixel']) else 'gradient_only') if admits(x['gradient'])
                      else ('pixel_only' if admits(x['pixel']) else 'neither')
                      for x in outputs if x['kind'] == kind)
        for kind in ('clean', 'degraded')}
    return output


if __name__ == '__main__':
    save(ROOT/'results/diagnostics.json', audit())
