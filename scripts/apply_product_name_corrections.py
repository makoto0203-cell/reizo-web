import json
from review_japan import api,ROOT
rows=json.load(open('data/product-name-corrections.json',encoding='utf-8'))
db=next(d for d in api(ROOT+'?name=reizo-products') if d['name']=='reizo-products')
path=ROOT+'/'+db['uuid']+'/query'
def q(sql,params):
 r=api(path,{'sql':sql,'params':params})
 if not all(x.get('success') for x in r):raise RuntimeError('D1 query failed')
 return r[0].get('results',[])
for j,old,new,c,source in rows:
 r=q('SELECT jan,name,category FROM public_products WHERE jan=?',[j])
 if len(r)!=1 or r[0]['name'] not in (old,new):
  print('SKIPPED',j,r);continue
 q('UPDATE public_products SET name=?,category=? WHERE jan=? AND name=?',[new,c,j,r[0]['name']])
 v=q('SELECT jan,name,category FROM public_products WHERE jan=?',[j])
 assert len(v)==1 and v[0]['name']==new and v[0]['category']==c
 print('VERIFIED',j,new,c)
 # Only inspect user-contributed overrides; do not overwrite users' entries.
 print('SHARED OVERRIDE',j,q('SELECT jan,name,category FROM products WHERE jan=?',[j]))
