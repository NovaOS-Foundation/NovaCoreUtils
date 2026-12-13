# SPDX-License-Identifier: MIT
"""Relire toutes les paires et produire les index sans transformer les sorties."""
import collections
import csv
import gzip
import json
import sys
from corpus import cases, inventory, FAMILIES
from lot import A, EXE, REF, digest, guard, verify


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def tsv(path, header, rows):
    with path.open('x') as out:
        writer = csv.writer(out, delimiter='\t', lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)


def review(label):
    guard()
    verify(REF, 'reference')
    path = A / label
    meta = json.loads((path / 'fixtures.json').read_text())
    require(meta['candidate'] == digest(EXE) == json.loads((A / 'build.json').read_text())[str(EXE)], 'find')
    require(meta['reference'] == digest(REF) != meta['candidate'], 'référence')
    require(meta['dev'] != meta['target_dev'], 'témoin de montage')
    forms = inventory()
    plan = json.loads((path / 'plan.json').read_text())
    require(json.loads((path / 'forms.json').read_text()) == forms, 'sources')
    require(plan == json.loads(json.dumps(cases(forms))), 'plan')
    with gzip.open(path / 'raw.jsonl.gz') as f:
        rows = list(map(json.loads, f))
    require(len({x['id'] for x in rows}) == len(plan) == len(rows), 'taille')
    tally = collections.defaultdict(collections.Counter)
    by_form = collections.defaultdict(list)
    checks = collections.Counter()
    index = []
    for line, (case,row) in enumerate(zip(plan,rows,strict=True), 1):
        key = case['id']
        require(all(row[k] == v for k,v in case.items()), key)
        a,b = row['ref'],row['candidate']
        fields = ['stdout','stderr','status','signal','tree','files','calls']
        require(set(a) == set(b) == set(fields), key)
        for side in (a,b):
            for field in ('stdout','stderr'):
                bytes.fromhex(side[field])
            require(side['signal'] == max(0,-side['status']), key)
        diff = [field for field in fields if a[field] != b[field]]
        require(diff == row['delta'], key)
        checks.update(field for field in fields if field not in diff)
        verdict = row['verdict']
        require(verdict == 'variable' or verdict == ('diff' if diff else 'same'), key)
        if verdict == 'variable' and diff:
            require(diff == ['stderr'] and '-D exec' in row['forms'], key)
            for pid,side in zip(row['child_pids'],(a,b),strict=True):
                require(f'(PID={pid})'.encode() in bytes.fromhex(side['stderr']), key)
        if row.get('limit'):
            require(a['status'] == 1 and a['stderr'] and a['files'][-1] == '', key)
        if 'remove' in case['args']:
            require(len(a['calls']) == 2, key)
            require(a['status'] == int('-noignore_readdir_race' in case['args']), key)
        if case['args'] == ['../scratch','-delete']:
            require(a['tree'] is None and a['status'] == 0, key)
        if case['args'] == ['wide','-type','f','-exec','@HELPER@','0','{}','+']:
            require(len(a['calls']) > 1 and sum(len(r['argv']) - 2 for r in a['calls']) == 720, key)
        tally[case['family']][verdict] += 1
        for token in case['forms']:
            by_form[token].append(row)
        index.append([key,line,case['family'],verdict,a['status'],b['status'],','.join(diff) or '-'])
    require(set(by_form) == set(forms), 'inventaire incomplet')
    control = json.loads((path / 'gnu-vs-gnu.json').read_text())
    require(len(control)==2 and control[0]['argv']==control[1]['argv'], 'témoin')
    for item in control:
        require(('(PID='+item['child']+')').encode() in bytes.fromhex(item['reply']['stderr']), 'PID')
    require(control[0]['reply']['stderr'] != control[1]['reply']['stderr'], 'témoin PID à revoir')
    report = path / 'report'
    report.mkdir()
    tsv(report / 'cases.tsv', ['id','raw_line','family','darwin','ref_status','status','delta'],index)
    form_rows = []
    for token,entry in forms.items():
        group = by_form[token]
        stats = collections.Counter(row['verdict'] for row in group)
        form_rows.append([token,entry['kind'],entry['source'],len(group),stats['same'],
                          stats['diff'],stats['variable'],','.join(r['id'] for r in group),
                          ','.join(entry['upstream_mentions']) or '-'])
    tsv(report / 'inventory.tsv', ['form','kind','source','planned','same','diff','variable',
        'cases','upstream_mentions'],form_rows)
    matrix = []
    for family in FAMILIES:
        count = tally[family]
        n = count.total()
        matrix.append(['Darwin-arm64',family,n,n,count['same'],count['diff'],count['variable'],0,0])
    tsv(report / 'profiles.tsv', ['profile','family','planned','run','same','diff','variable',
                                  'blocked','not_run'],matrix)
    print(dict(tally), checks, 'formes',len(forms), 'strictes',sum(r[3]==r[4] for r in form_rows))
    print('hors strict', [r[0] for r in form_rows if r[3]!=r[4]])
    if any(row['verdict'] == 'diff' for row in rows):
        return 1
    return 2 if any(row['verdict'] == 'variable' for row in rows) else 0


if __name__ == '__main__':
    if len(sys.argv)!=2 or not sys.argv[1].isalnum():
        raise SystemExit('verify.py campagne')
    sys.exit(review(sys.argv[1]))
