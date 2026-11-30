import collections,json,os,time,urllib.request,urllib.error
from classify_public import classify
CATS=['肉・魚・加工品','野菜・果物・豆類','乳製品・卵','主食・麺・パン','調味料・油','惣菜・即席食品','アイス・冷凍食品','お菓子・デザート','飲料','酒類','健康食品','日用品・その他']
EXAMPLES=[
'beef pork chicken fish seafood sausage ham tuna salmon 肉 魚 ハム 鮭 牛肉 豚肉 鸡肉 猪肉 生선 고기 참치',
'vegetables fruit beans nuts tofu seaweed 野菜 果物 豆腐 納豆 昆布 梅干 水果 蔬菜 豆类 과일 채소 두부',
'milk dairy cheese eggs yogurt butter 牛乳 乳製品 卵 チーズ ヨーグルト 牛奶 鸡蛋 奶酪 우유 치즈 계란',
'rice bread pasta noodles grains flour 米 パン 麺 小麦粉 うどん そば 米饭 面包 面条 쌀 빵 국수',
'seasoning sauce cooking oil spices soy sauce vinegar 調味料 醤油 油 みそ たれ 酱油 调味料 食用油 간장 소스 고추장',
'ready meals instant ramen prepared dishes curry soup 惣菜 即席食品 レトルト カップ麺 カレー おかず 方便面 速食 即食 라면 즉석식품',
'ice cream frozen food sorbet 冷凍食品 アイス 氷菓 冷凍餃子 冰淇淋 冷冻食品 아이스크림 냉동식품',
'snacks sweets candy desserts chocolate biscuit cake お菓子 チョコ グミ クッキー 菓子 糖果 巧克力 饼干 과자 초콜릿 사탕',
'non alcoholic beverage coffee tea juice soda cola bottled water 飲料 コーヒー お茶 ジュース 烏龍茶 咖啡 乌龙茶 果汁 음료 커피 차',
'alcoholic drinks beer wine whisky sake 酒 ビール ワイン 焼酎 日本酒 啤酒 葡萄酒 白酒 맥주 와인 소주',
'dietary supplements health food vitamins protein サプリメント 健康食品 ビタミン 保健品 维生素 영양제 비타민',
'household supplies non food cleaning shampoo detergent 日用品 洗剤 シャンプー 歯磨き粉 洗涤剂 日用品 세제 샴푸']
ROOT='/accounts/'+os.environ['CLOUDFLARE_ACCOUNT_ID']+'/d1/database'
def api(path,body=None):
 for attempt in range(5):
  try:
   req=urllib.request.Request('https://api.cloudflare.com/client/v4'+path,data=json.dumps(body).encode() if body is not None else None,headers={'Authorization':'Bearer '+os.environ['CLOUDFLARE_API_TOKEN'],'Content-Type':'application/json'})
   with urllib.request.urlopen(req,timeout=90) as r:d=json.load(r)
   if not d['success']:raise RuntimeError(str(d.get('errors')))
   return d['result']
  except (urllib.error.URLError,TimeoutError):
   if attempt==4:raise
   time.sleep(2**attempt)
db=next(d for d in api(ROOT+'?name=reizo-products') if d['name']=='reizo-products')
path=ROOT+'/'+db['uuid']+'/query'
def query(sql,params=None):
 r=api(path,{'sql':sql,'params':params or []})
 if not all(x.get('success',False) for x in r):raise RuntimeError('D1 statement failed')
 return r[0]
def counts():
 return {r['category']:r['n'] for r in query('SELECT category,COUNT(*) AS n FROM public_products GROUP BY category')['results']}
before=counts();print('BEFORE',json.dumps(before,ensure_ascii=False),flush=True)
rows=[];cursor=''
while True:
 batch=query("SELECT jan,name FROM public_products WHERE (category IS NULL OR category IN ('','未分類')) AND jan>? ORDER BY jan LIMIT 500",[cursor])['results']
 rows.extend(batch)
 if len(batch)<500:break
 cursor=batch[-1]['jan']
def save(records):
 # One parameterized CASE update per chunk, under D1 100 bound parameter limit.
 for i in range(0,len(records),25):
  part=records[i:i+25];params=[]
  for j,c,m in part:params.extend([j,c])
  params.extend(j for j,c,m in part)
  sql="UPDATE public_products SET category=CASE jan "+' '.join('WHEN ? THEN ?' for _ in part)+" END WHERE (category IS NULL OR category IN ('','未分類')) AND jan IN ("+','.join('?' for _ in part)+")"
  query(sql,params)
  with open('classification.jsonl','a',encoding='utf-8') as f:
   for j,c,m in part:f.write(json.dumps(dict(jan=j,category=c,method=m),ensure_ascii=False)+'\n')
open('classification.jsonl','w').close()
pending=[];known=[]
for r in rows:
 c,m=classify({},r['name'])
 if c in CATS:known.append((r['jan'],c,m))
 else:pending.append(r)
save(known)
print('Rule matched',len(known),'semantic targets',len(pending),flush=True)
if pending:
 from sentence_transformers import SentenceTransformer
 import torch,numpy as np
 torch.set_num_threads(4)
 model=SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2',device='cpu')
 refs=model.encode(EXAMPLES,normalize_embeddings=True,convert_to_numpy=True)
 for i in range(0,len(pending),128):
  batch=pending[i:i+128]
  vec=model.encode([r['name'][:240] for r in batch],batch_size=32,normalize_embeddings=True,convert_to_numpy=True)
  sim=vec@refs.T;out=[]
  for r,s in zip(batch,sim):
   order=np.argsort(s);best=int(order[-1]);score=float(s[best]);margin=score-float(s[order[-2]])
   # Conservative heuristic thresholds, not calibrated probabilities.
   c=CATS[best] if score>=0.42 and margin>=0.045 and len(r['name'].strip())>=2 else '要確認'
   out.append((r['jan'],c,'semantic' if c!='要確認' else 'fallback'))
  save(out)
  print('Saved semantic batch',i+len(batch),'/',len(pending),flush=True)
after=counts();unknown=sum(after.get(k,0) for k in (None,'','未分類'))
assert sum(before.values())==sum(after.values())
assert unknown==0
print('FINAL COUNTS',json.dumps(after,ensure_ascii=False),flush=True)
print('FINAL VERIFIED: unclassified 0; review',after.get('要確認',0),flush=True)
