import collections,gzip,json,os,re,time,urllib.request,urllib.error,unicodedata
ROOT='/accounts/'+os.environ['CLOUDFLARE_ACCOUNT_ID']+'/d1/database'
def api(path,body=None):
 for i in range(5):
  try:
   req=urllib.request.Request('https://api.cloudflare.com/client/v4'+path,data=json.dumps(body).encode() if body is not None else None,headers={'Authorization':'Bearer '+os.environ['CLOUDFLARE_API_TOKEN'],'Content-Type':'application/json'})
   with urllib.request.urlopen(req,timeout=90) as r:d=json.load(r)
   if not d['success']:raise RuntimeError(str(d.get('errors')))
   return d['result']
  except (urllib.error.URLError,TimeoutError):
   if i==4:raise
   time.sleep(2**i)
def norm(s):return unicodedata.normalize('NFKC',str(s or '')).casefold().strip()
# Whole product type phrases only. Do not infer from ingredients, country or brand alone.
TYPES={
'乳製品・卵':r'milk|cheese|yog[hu]+rt|kefir|burrata|ryazhenka|ряженка|молоко|кефир|творог|сыр|piim|juust|牛乳|ヨーグルト|チーズ|発酵乳|牛奶|酸奶|奶酪|우유|치즈',
'飲料':r'lemon tea|black tea|green tea|oolong tea|coffee|cola|coca.cola|black boss|juice|mineral water|чай|кофе|сок|レモンティー|ミルクティー|紅茶|緑茶|烏龍茶|乌龙茶|咖啡|果汁|커피|녹차',
'アイス・冷凍食品':r'ice cream|sorbet|gelato|мороженое|アイスクリーム|氷菓|冰淇淋|아이스크림',
'野菜・果物・豆類':r'tofu|silken tofu|sunflower seeds|pumpkin seeds|edamame|natto|lentils|豆腐|とうふ|納豆|ひまわりの種|豆腐干|두부|семечки подсолнечника',
'肉・魚・加工品':r'crab sticks|surimi|sausages?|bacon|ham|крабовые палочки|колбаса|ветчина|かまぼこ|カニカマ|ソーセージ|香肠|어묵',
'お菓子・デザート':r'belgian pralines|pralines|chocolate|cookies?|biscuits?|gummy candy|шоколад|печенье|конфеты|チョコレート|クッキー|グミ|巧克力|饼干|초콜릿',
'主食・麺・パン':r'rice|bread|pasta|spaghetti|udon|soba|хлеб|рис|макароны|食パン|うどん|そば|面包|米饭|빵',
'調味料・油':r'olive oil|soy sauce|vinegar|mayonnaise|sesame oil|соевый соус|оливковое масло|уксус|醤油|しょうゆ|オリーブオイル|酱油|간장',
'惣菜・即席食品':r'instant ramen|instant noodles|shin ramyun|ready meal|cup noodles|カップ麺|即席麺|レトルトカレー|方便面|즉석식품',
'酒類':r'beer|wine|whisky|whiskey|vodka|пиво|вино|водка|ビール|ウイスキー|啤酒|맥주',
'健康食品':r'dietary supplement|multivitamin|サプリメント|营养补充剂|영양제',
'日用品・その他':r'shampoo|toothpaste|laundry detergent|シャンプー|歯磨き粉|洗衣液|샴푸'}
TAG={
'乳製品・卵':{'milks','cow-milks','cheeses','yogurts','yoghurts','fermented-milks','eggs','butters'},
'飲料':{'coffees','teas','fruit-juices','soft-drinks','mineral-waters','energy-drinks','colas'},
'アイス・冷凍食品':{'ice-creams','sorbets','frozen-desserts','frozen-foods'},
'野菜・果物・豆類':{'tofu','fresh-fruits','fresh-vegetables','lentils','sunflower-seeds','pumpkin-seeds','natto'},
'肉・魚・加工品':{'surimi','sausages','hams','bacon','fish-fillets','canned-tunas'},
'お菓子・デザート':{'chocolates','biscuits','cookies','candies','pralines','crisps','cakes'},
'主食・麺・パン':{'breads','pastas','rices','flours','udon','soba'},
'調味料・油':{'soy-sauces','olive-oils','vinegars','mayonnaises','sesame-oils'},
'惣菜・即席食品':{'instant-noodles','ready-meals','prepared-meals','instant-soups'},
'酒類':{'beers','wines','whiskies','vodkas','sakes'},
'健康食品':{'dietary-supplements','food-supplements'},
'日用品・その他':{'shampoos','toothpastes','laundry-detergents'}}
def exact(s):
 s=norm(s);s=re.sub(r'\s+\d+(?:[.,]\d+)?\s*(?:g|kg|ml|l|克|毫升|個)\s*$','',s).strip()
 return {c for c,p in TYPES.items() if re.fullmatch(p,s)}
def evidence(p,name,translated=''):
 names=[name]+[p.get(k,'') for k in ('product_name','product_name_ja','product_name_en','generic_name','generic_name_ja','generic_name_en')]
 direct=set().union(*(exact(n) for n in names))
 tags={norm(t).split(':',1)[-1] for t in (p.get('categories_tags') or [])}
 tax={c for c,ts in TAG.items() if tags&ts}
 trans=exact(translated)
 allc=direct|tax|trans
 if len(allc)!=1:return None
 # Translation alone is never sufficient; exact original product type or specific taxonomy is required.
 if not (direct or tax):return None
 return next(iter(allc)),('taxonomy+name' if direct and tax else 'taxonomy' if tax else 'exact multilingual type')
def main():
 db=next(d for d in api(ROOT+'?name=reizo-products') if d['name']=='reizo-products');path=ROOT+'/'+db['uuid']+'/query'
 def query(sql,params=None):
  r=api(path,{'sql':sql,'params':params or []})
  if not all(x.get('success',False) for x in r):raise RuntimeError('D1 failed')
  return r[0]['results']
 def counts():return {r['category']:r['n'] for r in query('SELECT category,COUNT(*) AS n FROM public_products GROUP BY category')}
 before=counts();rows={};cursor=''
 while True:
  b=query("SELECT jan,name FROM public_products WHERE category='要確認' AND jan>? ORDER BY jan LIMIT 500",[cursor])
  rows.update((r['jan'],r['name']) for r in b)
  if len(b)<500:break
  cursor=b[-1]['jan']
 print('BEFORE',json.dumps(before,ensure_ascii=False),'TARGETS',len(rows),flush=True)
 meta=collections.defaultdict(list)
 with gzip.open('/tmp/off.jsonl.gz','rt',encoding='utf-8') as f:
  for line in f:
   try:p=json.loads(line);j=str(p.get('code',''));j='0'+j if len(j)==12 else j
   except (ValueError,TypeError,AttributeError):continue
   if j in rows:meta[j].append({k:p.get(k) for k in ('product_name','product_name_ja','product_name_en','generic_name','generic_name_ja','generic_name_en','categories_tags','brands','categories','ingredients_text')})
 # Translate all names with local multilingual model; original names remain intact.
 from transformers import AutoTokenizer,AutoModelForSeq2SeqLM
 import torch
 torch.set_num_threads(4)
 tokenizer=AutoTokenizer.from_pretrained('facebook/m2m100_418M')
 model=AutoModelForSeq2SeqLM.from_pretrained('facebook/m2m100_418M').eval()
 from langid import classify
 languages={'ja','zh','ko','ru','fr','de','es','it','et','nl','pl','pt','tr','uk','ar','th','vi','id','fi','sv','da','no','cs','hu','ro','bg','el','he','hi','ms','sr','sk','lt','lv'}
 groups=collections.defaultdict(list);translations={}
 for j,n in rows.items():
  lang=classify(n)[0]
  if lang in languages:groups[lang].append((j,n))
  else:translations[j]=n
 for lang,items in groups.items():
  if lang not in tokenizer.lang_code_to_id:continue
  tokenizer.src_lang=lang
  for i in range(0,len(items),32):
   batch=items[i:i+32];inputs=tokenizer([n[:240] for _,n in batch],return_tensors='pt',padding=True,truncation=True,max_length=96)
   with torch.inference_mode():out=model.generate(**inputs,forced_bos_token_id=tokenizer.get_lang_id('en'),max_new_tokens=48,num_beams=1)
   translations.update((j,t) for (j,_),t in zip(batch,tokenizer.batch_decode(out,skip_special_tokens=True)))
  print('Translated language',lang,len(items),flush=True)
 report=[];accepted=[]
 for j,n in rows.items():
  candidates=[evidence(p,n,translations.get(j,'')) for p in (meta.get(j) or [{}])]
  valid={x[0] for x in candidates if x}
  # Duplicate source entries must agree; conflicting or ambiguous products stay under review.
  hit=next((x for x in candidates if x),None) if len(valid)==1 and all(candidates) else None
  item=dict(jan=j,name=n,translation=translations.get(j,''),category=hit[0] if hit else '要確認',method=hit[1] if hit else 'review',metadata=meta.get(j,[]))
  report.append(item)
  if hit:accepted.append(item)
 with open('review-analysis.json','w',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False)
 for i in range(0,len(accepted),25):
  part=accepted[i:i+25];params=[]
  for r in part:params.extend([r['jan'],r['category']])
  params.extend(r['jan'] for r in part)
  query("UPDATE public_products SET category=CASE jan "+' '.join('WHEN ? THEN ?' for _ in part)+" END WHERE category='要確認' AND jan IN ("+','.join('?' for _ in part)+")",params)
 after=counts();assert sum(before.values())==sum(after.values());assert before.get('要確認',0)-after.get('要確認',0)==len(accepted)
 print('FINAL COUNTS',json.dumps(after,ensure_ascii=False),'NEWLY CLASSIFIED',len(accepted),flush=True)
if __name__=='__main__':main()
