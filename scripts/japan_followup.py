import json,re,collections,unicodedata
from review_japan import api,ROOT,evidence,norm
# Match explicit finished-product descriptions, not ingredients or flavor words.
RULES={
'飲料':r'い[・･\s]?ろ[・･\s]?は[・･\s]?す|ポカリスエット|アクエリアス|カフェ[オォ]レ|カフェラテ|ミネラルウォーター|天然水|炭酸水|コーヒー飲料|清涼飲料水|無糖紅茶|緑茶飲料|果汁飲料|soft drink|mineral water|sparkling water|coffee drink|café au lait|cafe au lait|pocari sweat|i lohas',
'乳製品・卵':r'牛乳|低脂肪乳|成分無調整乳|ヨーグルト|プロセスチーズ|ナチュラルチーズ|cream cheese|whole milk|low fat milk|plain yogurt|plain yoghurt',
'調味料・油':r'しょうゆ|醤油|味ぽん|ポン酢|みりん|料理酒|食用油|オリーブオイル|ごま油|ドレッシング|マヨネーズ|ケチャップ|コチュジャン|soy sauce|fish sauce|olive oil|sesame oil|salad dressing|mayonnaise|ketchup',
'野菜・果物・豆類':r'絹ごし豆腐|木綿豆腐|絹とうふ|木綿とうふ|納豆|枝豆|silken tofu|firm tofu|fermented soybeans',
'肉・魚・加工品':r'シャウエッセン|ウインナー|ウィンナー|ソーセージ|ロースハム|ベーコン|かまぼこ|カニカマ|さば水煮|ツナ缶|pork sausage|chicken sausage|crab sticks|canned tuna',
'お菓子・デザート':r'クッキー|ビスケット|ポテトチップス|せんべい|キャンディ|グミ|チョコレート|プリン|ゼリー|potato chips|rice crackers|gummy candy|chocolate bar',
'アイス・冷凍食品':r'雪見だいふく|アイスクリーム|アイスバー|氷菓|冷凍餃子|冷凍うどん|冷凍チャーハン|ice cream|frozen dumplings|frozen fried rice',
'主食・麺・パン':r'食パン|ロールパン|パックごはん|スパゲッティ|乾麺|干しうどん|干しそば|white bread|sandwich bread|dried pasta',
'惣菜・即席食品':r'カップヌードル|カップラーメン|カップ焼きそば|即席めん|即席麺|レトルトカレー|ボンカレー|インスタントスープ|instant noodles|instant ramen|cup noodles|ready meal',
'酒類':r'ビール|発泡酒|ウイスキー|ウィスキー|チューハイ|缶チューハイ|日本酒|焼酎|lager beer|draft beer|whisky|whiskey',
'健康食品':r'サプリメント|dietary supplement|food supplement',
'日用品・その他':r'シャンプー|歯磨き粉|歯みがき粉|洗濯洗剤|laundry detergent|toothpaste'}
# Specific taxonomy leaves; parent tags deliberately omitted.
TAGS={'飲料':{'bottled-waters','spring-waters','sparkling-waters','flavored-waters','iced-teas','iced-coffees','coffee-drinks','sports-drinks','carbonated-drinks','non-alcoholic-beverages'},'調味料・油':{'dressings','salad-dressings','ketchups','ponzu-sauces','fish-sauces','cooking-oils','vegetable-oils','miso-pastes'},'乳製品・卵':{'cream-cheeses','processed-cheeses','whole-milks','skimmed-milks','plain-yogurts'},'肉・魚・加工品':{'pork-sausages','canned-fish','fish-cakes','cooked-hams'},'お菓子・デザート':{'potato-crisps','rice-crackers','gummy-candies','chocolate-bars','puddings'},'アイス・冷凍食品':{'ice-cream-bars','frozen-dumplings','frozen-ready-made-meals'},'惣菜・即席食品':{'instant-ramen','cup-noodles','instant-noodle-soups'},'主食・麺・パン':{'white-breads','dried-pastas','cooked-rices'},'野菜・果物・豆類':{'soybean-curds','fermented-soybeans'},'酒類':{'lagers','japanese-sakes','shochu'}}
def classify(n,entries):
 candidates=set()
 for p in entries or [{}]:
  names=[norm(n)]+[norm(p.get(k)) for k in ('product_name','product_name_ja','product_name_en','generic_name','generic_name_ja','generic_name_en')]
  tags={norm(t).split(':',1)[-1] for t in (p.get('categories_tags') or [])}
  local=set()
  old=evidence(p,n)
  if old:local.add(old[0])
  local.update(c for c,ts in TAGS.items() if tags&ts)
  for name in names:
   if re.search(r'風味|フレーバー|味の|flavou?r|style|風|ノンアルコール|non.alcoholic|alcohol.free',name):continue
   for c,rule in RULES.items():
    # Japanese names can omit spaces; English names require word boundaries.
    for m in re.finditer(rule,name):
     if m.group().isascii() and ((m.start()>0 and name[m.start()-1].isalnum()) or (m.end()<len(name) and name[m.end()].isalnum())):continue
     local.add(c)
  if len(local)!=1:return None
  candidates.update(local)
 return next(iter(candidates)) if len(candidates)==1 else None
def main():
 db=next(d for d in api(ROOT+'?name=reizo-products') if d['name']=='reizo-products');path=ROOT+'/'+db['uuid']+'/query'
 def query(sql,params=None):
  r=api(path,{'sql':sql,'params':params or []})
  if not all(x.get('success',False) for x in r):raise RuntimeError('D1 failed')
  return r[0]['results']
 def counts():return {r['category']:r['n'] for r in query('SELECT category,COUNT(*) AS n FROM public_products GROUP BY category')}
 before=counts();report=json.load(open('prior/review-analysis.json',encoding='utf-8'));accepted=[];remaining=[]
 for row in report:
  if row['category']!='要確認':continue
  c=classify(row['name'],row['metadata'])
  (accepted if c else remaining).append(dict(row,category=c or '要確認'))
 # Verify current rows before writing; preserve already classified products.
 current={};cursor=''
 while True:
  rows=query("SELECT jan,name FROM public_products WHERE category='要確認' AND jan>? ORDER BY jan LIMIT 500",[cursor]);current.update((r['jan'],r['name']) for r in rows)
  if len(rows)<500:break
  cursor=rows[-1]['jan']
 accepted=[r for r in accepted if current.get(r['jan'])==r['name']]
 remaining=[r for r in remaining if current.get(r['jan'])==r['name']]
 for i in range(0,len(accepted),25):
  part=accepted[i:i+25];params=[]
  for r in part:params.extend([r['jan'],r['category']])
  params.extend(r['jan'] for r in part)
  query("UPDATE public_products SET category=CASE jan "+' '.join('WHEN ? THEN ?' for _ in part)+" END WHERE category='要確認' AND jan IN ("+','.join('?' for _ in part)+")",params)
 after=counts();assert sum(before.values())==sum(after.values());assert before.get('要確認',0)-after.get('要確認',0)==len(accepted)
 with open('japan-followup.json','w',encoding='utf-8') as f:json.dump({'accepted':accepted,'remaining':remaining},f,ensure_ascii=False)
 print('FINAL COUNTS',json.dumps(after,ensure_ascii=False),'NEWLY CLASSIFIED',len(accepted),'A REMAINING',len(remaining),flush=True)
if __name__=='__main__':main()
