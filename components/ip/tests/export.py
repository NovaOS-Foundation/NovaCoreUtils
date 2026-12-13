#!/usr/bin/env python3
"""Export only verdicts, synthetic inputs and public diagnostics, never live dumps."""
import json,re,sys,hashlib
from pathlib import Path
from collections import Counter

raw,fixture,dest=map(Path,sys.argv[1:])
dest.mkdir(exist_ok=True)
data=json.loads((raw/'summary.json').read_text())
model=json.loads(fixture.read_text())
rows=[json.loads(line) for line in (raw/'cases.jsonl').read_text().splitlines()]
local={'model','view','object-prefix','command-prefix','fixture'}
for row in rows:
    if row['family'] in local:row['linux']='instrumented-only'
    assert set(row)<={'family','case','verdict','reference','status','linux','effect','selected','json_types',
                     'reference_status','stdout','stderr','signal','handler','source','darwin','reason','diagnostic'}
    for k in ('reason','diagnostic','case'):
        s=row.get(k,'')
        if not s:continue
        assert '/Users/' not in s
        if row['family'] not in ('model','model-refusal'):
            assert not re.search(r'(?:[0-9a-f]{2}:){5}[0-9a-f]{2}',s,re.I),k
            assert not re.search(r'(?<![\d.])(?!(?:127\.0\.0\.1|192\.0\.2\.1)\b)(?:\d+\.){3}\d+\b',s),k
        if k=='diagnostic':assert not any(c in s for c in ('\0','\x1b'))
# Cause is assigned to the first discriminating option. Never edit either stream.
diffs=[]
for i,row in enumerate(x for x in rows if x['family']=='frontend'):
    if row['verdict']!='D':continue
    for side in ('front','ref'):
        for ext in ('out','err'):
            b=(raw/f'{side}{i}.{ext}').read_bytes()
            row[side+'_'+ext+'_sha256']=hashlib.sha256(b).hexdigest()
    diffs.append(row['case'])
(dest/'cases.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'),ensure_ascii=False)+'\n' for r in rows))
(dest/'model.json').write_text(json.dumps(model,indent=2)+'\n')
def mdtable(title):
    return [f'| {title} | Prévus | Exécutés | Identiques | Divergents | Non comparables | Bloqués | Non exécutés |',
            '|---|---:|---:|---:|---:|---:|---:|---:|']
def line(name,group):
    v=Counter(r['verdict'] for r in group)
    return f"| {name} | {len(group)} | {len(group)} | {v['I']} | {v['D']} | {v['NC']} | 0 | 0 |"
report=['# Résultats par famille','',*mdtable('Famille')]
for family in dict.fromkeys(r['family'] for r in rows):
    report.append(line(family,[r for r in rows if r['family']==family]))
report.append(line('Total local',rows))
linux=sum(r['linux']=='blocked' for r in rows)
report.extend([f'| Paires Linux, axe séparé | {linux} | 0 | 0 | 0 | 0 | {linux} | 0 |','',
    'Les blocages sont disjoints des autres non-exécutions. Le plan de paires compte les invocations du produit, reprises comprises. Le total local compte les assertions par famille. Les couples objet-verbe sans paramètres exercent la sélection et le refus. Ils ne mesurent pas la couverture de tous les attributs.','',
    '## Détail de la famille object','',*mdtable('Nom')])
for t in data['objects']:
    group=[r for r in rows if r['family']=='object' and r['case'].split()[0]==t['name']]
    assert [r['case'] for r in group]==t['scenarios']
    report.append(line(t['name'],group))
    t['reads']=sum(r['darwin']=='read' for r in group)
    t['unverified']='nested parameters, Linux effects and output'
    t['reference']='ip/ip.c:'+str(t['dispatch'])
    t['specification']='upstream/evidence.jsonl'
    t['views']=[v for v in model['views'] if v.split()[0]==t['canonical']]
    if t['name']=='monitor':t['views']=['bounded synthetic events']
report.extend(['','## Capacités par nom','','| Nom | Fonction | Lecture Darwin | Cas de lecture réussis | Effets simulés | Première sonde |',
    '|---|---|---|---:|---:|---|'])
for t in data['objects']:
    probe=next((x for x in t['scenarios'] if x.endswith(' show')),t['scenarios'][0])
    report.append(f"| {t['name']} | {t['handler']} | {t['darwin']} | {t['reads']} | {len(t['simulation'])} | `ip {probe}` |")
report.extend(['','Les alias réutilisent les effets du gestionnaire canonique. Les lectures avec paramètres, les événements et les refus sur données fictives figurent dans les autres familles. Les indices du modèle commencent à zéro.',''])
data['local']=dict(Counter(r['verdict'] for r in rows))
data['linux_pairs_blocked']=linux
data['differing_cases']=diffs
(dest/'matrix.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
(dest/'tables.md').write_text('\n'.join(report))
print('export',len(rows),data['local'],linux)
