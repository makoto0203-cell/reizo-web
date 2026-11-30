import csv,gzip,json,os,re,collections,urllib.request,urllib.parse,zipfile,io,html
from review_japan import api,ROOT,norm,evidence
from japan_followup import classify
def gtin(s):
 s=str(s or '').strip()
 if not s.isascii() or not s.isdigit() or len(s) not in (8,12,13,14):return None
 if sum(int(x)*(3 if i%2 else 1) for i,x in enumerate(reversed(s)))%10:return None
 return s.zfill(14)
def download(url,path):
 req=urllib.request.Request(url,headers={'User-Agent':'REIZO open data classification / github.com/makoto0203-cell/reizo-web'})
 with urllib.request.urlopen(req,timeout=120) as r,open(path,'wb') as f:
  import shutil
  shutil.copyfileobj(r,f)
def usda_category(s):
 s=norm(s)
 rules={
 '飲料':r'bottled water|water|soft drinks|soda|sports drinks|energy drinks|coffee and tea|coffee|tea|fruit juice|fruit drinks|juice and juice drinks|non-alcoholic beverages',
 '乳製品・卵':r'milk|milk and milk substitutes|cheese|yogurt|yogurt and yogurt drinks|eggs and egg substitutes|butter',
 '調味料・油':r'condiments|salad dressings|oils|vegetable oils|mayonnaise|ketchup|mustard|vinegar|spices and extracts|seasoning and spices|sauces and gravies|dips and spreads',
 'お菓子・デザート':r'cookies and biscuits|cookies|candy|chocolate|chocolate and candy|cakes and pastries|snack bars|potato chips|chips and crisps|pudding',
 'アイス・冷凍食品':r'ice cream and frozen yogurt|ice cream|frozen desserts|frozen meals|frozen entrees',
 '主食・麺・パン':r'breads and buns|bread|pasta|rice|flours and corn meal|cereal|breakfast cereals|grain based products',
 '肉・魚・加工品':r'sausages|bacon|ham|packaged meat|processed meat|canned seafood|fish and seafood|poultry',
 '野菜・果物・豆類':r'fresh fruit|fresh vegetables|canned vegetables|canned fruit|beans and legumes|tofu|dried fruit',
 '惣菜・即席食品':r'instant noodles|prepared meals|ready to eat meals|soups|shelf stable meals',
 '酒類':r'beer|wine|spirits|alcoholic beverages',
 '健康食品':r'dietary supplements|vitamins and supplements'}
 matches=[c for c,p in rules.items() if re.fullmatch(p,s)]
 return matches[0] if len(matches)==1 else None
def sister_category(p,source):
 # A non-food product type in the dedicated beauty/pet database is sufficient
 # only when the entry has an actual name and category information.
 tags=p.get('categories_tags') or []
 name=p.get('product_name_ja') or p.get('product_name') or ''
 if not name.strip() or not tags:return None
 if source in ('beauty','petfood'):return '日用品・その他'
 # General products database can contain mixed types; do not assume non-food.
 c=classify(name,[p])
 return c
def main():
 db=next(d for d in api(ROOT+'?name=reizo-products') if d['name']=='reizo-products')
 path=ROOT+'/'+db['uuid']+'/query'
 def query(sql,params=None):
  r=api(path,{'sql':sql,'params':params or []})
  if not all(x.get('success') for x in r):raise RuntimeError('D1 query failed')
  return r[0]['results']
 def counts():return {r['category']:r['n'] for r in query('SELECT category,COUNT(*) AS n FROM public_products GROUP BY category')}
 before=counts();prior=json.load(open('prior/japan-followup.json',encoding='utf-8'))['remaining']
 current={};cursor=''
 while True:
  rows=query("SELECT jan,name FROM public_products WHERE category='要確認' AND jan>? ORDER BY jan LIMIT 500",[cursor]);current.update((r['jan'],r['name']) for r in rows)
  if len(rows)<500:break
  cursor=rows[-1]['jan']
 targets={gtin(r['jan']):r for r in prior if current.get(r['jan'])==r['name'] and gtin(r['jan'])}
 hits=collections.defaultdict(list);statuses={}
 for source,domain in [('beauty','openbeautyfacts'),('petfood','openpetfoodfacts'),('product','openproductsfacts')]:
  url='https://static.'+domain+'.org/data/'+domain+'-products.jsonl.gz'
  try:
   download(url,'/tmp/'+source+'.gz')
   n=0;matched=0;eligible=0;local=collections.defaultdict(list)
   with gzip.open('/tmp/'+source+'.gz','rt',encoding='utf-8') as f:
    for line in f:
     p=json.loads(line);n+=1;k=gtin(p.get('code'))
     if k not in targets:continue
     matched+=1;c=sister_category(p,source)
     if c:eligible+=1
     local[k].append(dict(source=source,category=c,detail=p.get('categories_tags') or [],name=p.get('product_name_ja') or p.get('product_name') or ''))
   for k,v in local.items():hits[k].extend(v)
   statuses[source]=dict(rows=n,matches=matched,eligible=eligible,url=url)
  except Exception as e:statuses[source]=dict(error=type(e).__name__,url=url)
  print('SOURCE',source,statuses[source],flush=True)
 try:
  page=urllib.request.urlopen('https://fdc.nal.usda.gov/download-datasets/',timeout=60).read().decode('utf-8')
  urls=re.findall(r'(?:https://fdc\.nal\.usda\.gov)?/fdc-datasets/FoodData_Central_branded_food_csv_\d{4}-\d{2}-\d{2}\.zip',html.unescape(page),re.I)
  if not urls:raise RuntimeError('Official branded CSV link unavailable')
  url=urllib.parse.urljoin('https://fdc.nal.usda.gov',max(urls,key=lambda x:re.search(r'\d{4}-\d{2}-\d{2}',x).group()))
  download(url,'/tmp/usda.zip')
  n=0;matched=0;eligible=0;local=collections.defaultdict(list)
  with zipfile.ZipFile('/tmp/usda.zip') as z:
   files=[x for x in z.namelist() if x.endswith('/branded_food.csv') or x=='branded_food.csv']
   if len(files)!=1:raise RuntimeError('Missing branded_food.csv')
   with z.open(files[0]) as f:
    reader=csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig',newline=''))
    if not {'gtin_upc','branded_food_category'}.issubset(reader.fieldnames or []):raise RuntimeError('Unexpected USDA columns')
    for row in reader:
     n+=1;k=gtin(row.get('gtin_upc'))
     if k not in targets:continue
     matched+=1;c=usda_category(row.get('branded_food_category'))
     if c:eligible+=1
     local[k].append(dict(source='usda',category=c,detail=row.get('branded_food_category'),fdc_id=row.get('fdc_id')))
   for k,v in local.items():hits[k].extend(v)
  statuses['usda']=dict(rows=n,matches=matched,eligible=eligible,url=url)
 except Exception as e:statuses['usda']=dict(error=type(e).__name__,message=str(e)[:200])
 print('SOURCE usda',statuses['usda'],flush=True)
 accepted=[];remaining=[]
 for k,r in targets.items():
  found=hits[k];cats={x['category'] for x in found}
  c=next(iter(cats)) if len(cats)==1 and None not in cats else None
  item=dict(jan=r['jan'],name=r['name'],category=c or '要確認',evidence=found)
  (accepted if c else remaining).append(item)
 # Preserve full evidence and source attribution. Public data remains in ODbL table.
 with open('open-source-review.json','w',encoding='utf-8') as f:json.dump(dict(sources=statuses,accepted=accepted,remaining=remaining),f,ensure_ascii=False)
 # If any source failed, do not finalize categories without cross-source conflict checks.
 if any('error' in s for s in statuses.values()):raise RuntimeError('At least one source failed; evidence saved, no D1 changes')
 for i in range(0,len(accepted),25):
  part=accepted[i:i+25];params=[]
  for r in part:params.extend([r['jan'],r['category']])
  params.extend(r['jan'] for r in part)
  query("UPDATE public_products SET category=CASE jan "+' '.join('WHEN ? THEN ?' for _ in part)+" END WHERE category='要確認' AND jan IN ("+','.join('?' for _ in part)+")",params)
 after=counts();assert sum(before.values())==sum(after.values());assert before.get('要確認',0)-after.get('要確認',0)==len(accepted)
 print('FINAL COUNTS',json.dumps(after,ensure_ascii=False),'NEWLY CLASSIFIED',len(accepted),'A REMAINING',len(remaining),flush=True)
if __name__=='__main__':main()
