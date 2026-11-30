import json,hashlib,collections
from review_japan import api,ROOT
m=json.load(open('data/multilingual-workbook-review.json',encoding='utf-8'))
rows=sorted(json.load(open('prior/open-source-review.json',encoding='utf-8'))['remaining'],key=lambda r:r['jan'])
assert len(rows)==len(m['codes'])==1262
assert hashlib.sha256(json.dumps([[r['jan'],r['name']] for r in rows],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()==m['identity_sha256']
selected=[(r['jan'],r['name'],m['categories'][int(c,16)]) for r,c in zip(rows,m['codes']) if c not in '-8']
assert len(selected)==504 and len(set(j for j,n,c in selected))==504
assert collections.Counter(c for j,n,c in selected)=={'お菓子・デザート':132,'飲料':68,'健康食品':56,'主食・麺・パン':55,'野菜・果物・豆類':40,'肉・魚・加工品':33,'惣菜・即席食品':32,'調味料・油':30,'乳製品・卵':29,'酒類':16,'アイス・冷凍食品':12,'日用品・その他':1}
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
print('WORKBOOK VERIFIED',len(selected),'UPDATED',len(eligible),'SKIPPED',dict(skips),'FINAL COUNTS',json.dumps(after,ensure_ascii=False),flush=True)
