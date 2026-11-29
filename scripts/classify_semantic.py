import json,os,collections,urllib.request,gzip,sys
from classify_public import classify
from import_off import quote
CATS=['肉・魚・加工品','野菜・果物・豆類','乳製品・卵','主食・麺・パン','調味料・油','惣菜・即席食品','アイス・冷凍食品','お菓子・デザート','飲料','酒類','健康食品','日用品・その他','要確認']
rows=json.load(open('existing.json')); targets={r['jan']:r for r in rows if not r['category'] or r['category']=='未分類'}; meta={}
with gzip.open('/tmp/off.jsonl.gz','rt',encoding='utf-8') as f:
 for line in f:
  try:p=json.loads(line);j=str(p.get('code',''));j='0'+j if len(j)==12 else j
  except (ValueError,TypeError,AttributeError):continue
  if j not in targets:continue
  fields={k:p.get(k) for k in ('product_name','product_name_ja','product_name_en','brands','categories','categories_tags','generic_name','ingredients_text','quantity','labels_tags') if p.get(k)}
  if j not in meta or len(str(fields))>len(str(meta[j])):meta[j]=fields
key=os.environ.get('OPENAI_API_KEY','')
# Optional semantic model only with existing authorized API credentials; no paid calls without explicit budget.
# Free local multilingual zero-shot model, run in batches on CPU.
from transformers import pipeline
import torch
torch.set_num_threads(2)
model=pipeline('zero-shot-classification',model='MoritzLaurer/mDeBERTa-v3-base-mnli-xnli',device=-1)
labels=['meat fish seafood','vegetables fruit beans nuts','milk dairy cheese eggs','rice bread pasta noodles grains','seasoning sauce cooking oil spices','ready meals instant ramen prepared dishes','ice cream frozen food','snacks sweets candy desserts','non alcoholic beverages coffee tea juice','alcoholic drinks beer wine','dietary supplements health food','household supplies non food','unknown or meaningless product']
def semantic_text(r):
 p=meta.get(r['jan'],{})
 return ' | '.join([r['name']]+[str(p[k])[:180] for k in ('product_name_ja','product_name','product_name_en','brands','generic_name','categories','categories_tags','quantity') if p.get(k)])[:700]
report=[]; pending=[]
for j,r in targets.items():
 p=meta.get(j,{})
 c,m=classify(p,r['name'])
 if c in CATS and c!='要確認':report.append(dict(jan=j,category=c,method=m))
 else:pending.append(r)
for i in range(0,len(pending),16):
 batch=pending[i:i+16]
 try:
  results=model([semantic_text(r) for r in batch],candidate_labels=labels,hypothesis_template='This product is {}.',batch_size=16,truncation=True)
  for r,z in zip(batch,results):
   score=z['scores'][0];margin=score-z['scores'][1];c=CATS[labels.index(z['labels'][0])]
   if score<0.48 or margin<0.12:c='要確認'
   report.append(dict(jan=r['jan'],category=c,method='fallback' if c=='要確認' else 'semantic',score=score))
 except Exception as e:
  raise RuntimeError('Semantic batch failed; no database changes applied') from e
assert len(report)==len(targets)==len({r['jan'] for r in report})
assert all(r['category'] in CATS for r in report)
with open('categories.sql','w') as f:
 for r in report:f.write("UPDATE public_products SET category="+quote(r['category'])+" WHERE jan="+quote(r['jan'])+" AND (category IS NULL OR category IN ('','未分類'));\n")
json.dump(report,open('categories.json','w'),ensure_ascii=False)
print('New classifications:',json.dumps(collections.Counter(r['category'] for r in report),ensure_ascii=False))
print('Step 3 fallback:',sum(r['method']=='fallback' for r in report))
