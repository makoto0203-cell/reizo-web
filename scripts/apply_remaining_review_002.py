import json,collections
from review_japan import api,ROOT
m=json.load(open('data/remaining-review-002.json',encoding='utf-8'))
rows=json.load(open('prior/unclassified.json',encoding='utf-8'))
assert len(rows)==m['source_count'] and len(set(r['jan'] for r in rows))==len(rows)
selected=[(rows[int(i)-1]['jan'],rows[int(i)-1]['name'],m['categories'][c]) for i,c in m['map'].items()]
assert all(rows[int(i)-1]['category']=='要確認' and 201<=int(i)<=400 for i in m['map'])
db=next(d for d in api(ROOT+'?name=reizo-products') if d['name']=='reizo-products')
path=ROOT+'/'+db['uuid']+'/query'
def q(sql,params=None):
 r=api(path,{'sql':sql,'params':params or []})
 if not all(x.get('success') for x in r):raise RuntimeError('D1 query failed')
 return r[0]['results']
def counts():return {r['category']:r['n'] for r in q('SELECT category,COUNT(*) AS n FROM public_products GROUP BY category')}
before=counts();eligible=[];skips=collections.Counter()
for i in range(0,len(selected),50):
 batch=selected[i:i+50];found={r['jan']:r for r in q('SELECT jan,name,category FROM public_products WHERE jan IN ('+','.join('?' for _ in batch)+')',[j for j,n,c in batch])}
 for j,n,c in batch:
  r=found.get(j)
  if not r or r['name']!=n:skips['identity mismatch']+=1
  elif r['category']!='要確認':skips['already classified']+=1
  else:eligible.append((j,n,c))
assert not skips['identity mismatch']
for i in range(0,len(eligible),20):
 batch=eligible[i:i+20];params=[v for j,n,c in batch for v in (j,c)]+[v for j,n,c in batch for v in (j,n)]
 q("UPDATE public_products SET category=CASE jan "+' '.join('WHEN ? THEN ?' for _ in batch)+" END WHERE category='要確認' AND ("+' OR '.join('(jan=? AND name=?)' for _ in batch)+")",params)
 found={r['jan']:r['category'] for r in q('SELECT jan,category FROM public_products WHERE jan IN ('+','.join('?' for _ in batch)+')',[j for j,n,c in batch])}
 assert all(found.get(j)==c for j,n,c in batch)
after=counts()
assert sum(before.values())==sum(after.values())
assert before.get('要確認',0)-after.get('要確認',0)==len(eligible)
print('BATCH VERIFIED',len(selected),'UPDATED',len(eligible),'SKIPPED',dict(skips),'FINAL COUNTS',json.dumps(after,ensure_ascii=False),flush=True)
