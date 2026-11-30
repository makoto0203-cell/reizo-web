from review_japan import api,ROOT
import json
db=next(d for d in api(ROOT+'?name=reizo-products') if d['name']=='reizo-products')
cursor=''
rows=[]
while True:
 r=api(ROOT+'/'+db['uuid']+'/query',{'sql':"SELECT jan,name,category FROM public_products WHERE category!='要確認' AND jan>? ORDER BY jan LIMIT 500",'params':[cursor]})[0]['results']
 rows+=r
 if len(r)<500:break
 cursor=r[-1]['jan']
print('TOTAL',len(rows))
with open('classified-name-inventory.json','w') as f:json.dump(rows,f,ensure_ascii=False)
