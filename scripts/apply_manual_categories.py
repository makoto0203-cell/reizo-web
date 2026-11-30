import json
from review_japan import api,ROOT
db=next(d for d in api(ROOT+'?name=reizo-products') if d['name']=='reizo-products')
path=ROOT+'/'+db['uuid']+'/query'
def q(sql,params=[]):
 r=api(path,{'sql':sql,'params':params})
 if not all(x.get('success') for x in r):raise RuntimeError('D1 failed')
 return r[0]
rows=json.load(open('data/manual-category-evidence.json',encoding='utf-8'))
allowed={'健康食品','お菓子・デザート','飲料','乳製品・卵','アイス・冷凍食品','肉・魚・加工品','野菜・果物・豆類','主食・麺・パン','調味料・油','惣菜・即席食品','酒類','日用品・その他'}
updated=0
for jan,name,category,source in rows:
 assert category in allowed and source
 old=q('SELECT name,category FROM public_products WHERE jan=?',[jan])['results']
 if not old or old[0]['name']!=name or old[0]['category']!='要確認':continue
 q("UPDATE public_products SET category=? WHERE jan=? AND name=? AND category='要確認'",[category,jan,name])
 new=q('SELECT category FROM public_products WHERE jan=?',[jan])['results']
 assert new[0]['category']==category
 updated+=1
print('UPDATED',updated,'COUNTS',q('SELECT category,COUNT(*) AS n FROM public_products GROUP BY category')['results'])
