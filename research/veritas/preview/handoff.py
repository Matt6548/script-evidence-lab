"""Private, single-request adaptation and a fixed public-source research case."""
import json
import sys
from sources import HERE, ASSETS, ASTRA, git, sha
from core import API, analyze, index_hash, parse_request
from geometry import MUSEUM, REGIONS, ANGLES, neighbors, rank, region

CASE = 'met-544320-a1'
SOURCE = 'https://www.metmuseum.org/art/collection/search/544320'
MEANING = 'https://www.metmuseum.org/art/collection/search/548476'
PIN = '577837f7cc1fabca01be8860e3f30cc8ac10e61e895e441351a8da6b74c5f05a'
WORKER = '1bedd40a03863bf04b0f3658cf42dcc81da1f355'


def checked_image():
    raw = git(HERE, 'show', ASTRA+':studio/static/collection/544320.webp')
    if sha(raw) != PIN or MUSEUM[0]['sha256'] != PIN or MUSEUM[0]['objectID'] != 544320:
        raise ValueError('source digest mismatch')
    return raw


def fixed_case():
    checked_image()
    pool = neighbors('a1', 0, True)
    records = []
    for item in rank(pool, 'context'):
        target = item['id']
        xywh = next(row[2:] for row in REGIONS if row[0] == target)
        records.append(dict(id=target, xywh=xywh, ccw=item['turn'],
                            gray_sha256=sha(region(target).tobytes()),
                            **{k: round(item[k], 8) for k in ('gradient', 'surround', 'context', 'pixel')}))
    return dict(schema='sel.run.v1', input_sha256=PIN, method='veritas.stela.context', version='3.0',
                preprocessing=['Native unrotated image, xywh in pixels', 'Pillow L luminance, 28 square, aspect preserved, mean border',
                               'Unsigned gradients, 4 x 4 cells, eight orientations'],
                parameters=dict(case=CASE, source_revision=ASTRA, query='a1', xywh=REGIONS[0][2:],
                                query_gray_sha256=sha(region('a1').tobytes()),
                                regions_sha256=sha((HERE/'regions.json').read_bytes()),
                                assets_sha256=sha((ASSETS/'grayscale.json').read_bytes()),
                                algorithm_sha256=sha((HERE/'geometry.py').read_bytes()), worker_revision=WORKER,
                                rotations_ccw=list(ANGLES), center_weight=.8, context_weight=.2,
                                score_is_probability=False, review='pending', publish=False, training=False,
                                candidates=records),
                seed=0, observations=['An upper loop, horizontal bar and long stroke are visible.',
                                      'The museum describes a commemorative stela. Crop labels await specialist review.'],
                hypotheses=['The loop and crossbar resemble an ankh. The Met documents the association with life independently.',
                            'A rotated bird-like outline also scores near the second candidate. Similar edges can explain a false match.'],
                limitations='Single-object comparison. Scores are uncalibrated. No translation or automatic identification. Local review only.',
                evidence=[SOURCE, MEANING, 'urn:sha256:'+PIN, 'https://creativecommons.org/publicdomain/zero/1.0/'])


def adapt(wire, original, expected):
    """Recompute v1 in-process. Only exact UTF-8 text or an exact canonical binary mask."""
    if type(wire) != bytes or len(wire) > 16384 or type(original) != bytes or len(original) > 2048 or sha(original) != expected:
        raise ValueError('binding')
    request = parse_request(wire)
    if type(request) != dict or request.get('version') != API:
        raise ValueError('request')
    task = request.get('task')
    if task == 'shape':
        if request.get('mask') != list(original) or len(original) != 784:
            raise ValueError('mask')
        source = 'kmnist'
        preprocessing = ['Binary mask, row-major, 28 by 28, byte values 0 and 1']
    elif task in ('restore', 'parallel'):
        if original.decode('utf-8') != request.get('text') or request.get('lang') not in ('la', 'grc'):
            raise ValueError('text')
        source = 'sicily'
        preprocessing = [
            'v1 NFD normalization, uppercase, remove marks, whitespace and selected punctuation']
    else:
        raise ValueError('task')
    response = analyze(request)
    digest = index_hash(source)
    if response.get('index_sha256', digest) != digest:
        raise ValueError('index')
    normalized = response.get('observed', {}).get('normalized')
    params = dict(task=task, language=request.get('lang'), worker_revision=WORKER, request_sha256=sha(wire),
                  index_sha256=digest, worker_sha256=sha((HERE.parent/'core.py').read_bytes()),
                  status=response['status'], reason=response.get('reason'), score_is_probability=False,
                  normalized_sha256=sha(normalized.encode()) if normalized else (
                      expected if task == 'shape' else None),
                  candidates=response['hypotheses'], review='pending', training=False, publish=False)
    return dict(schema='sel.run.v1', input_sha256=expected, method=response.get('method', 'scope_check'),
                version=API, preprocessing=preprocessing, parameters=params, seed=0,
                observations=[response['status']], hypotheses=[
                    str(h.get('reference_id', h.get('proposed_span'))) for h in response['hypotheses']],
                limitations=response.get('limitation', response.get('reason', 'Review required')) +
                '. Private, unverified, no probability, identity, translation or dating.',
                evidence=['urn:sha256:'+digest, 'https://github.com/Matt6548/script-evidence-lab/blob/'+WORKER +
                          '/research/veritas/data/'+source+'/index.jsonl'])


if __name__ == '__main__':
    if sys.argv[1:] != ['--fixed-case']:
        raise SystemExit('Only --fixed-case is exposed')
    print(json.dumps(fixed_case(), sort_keys=True, indent=2))
