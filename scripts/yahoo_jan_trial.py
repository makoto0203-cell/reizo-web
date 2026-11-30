import collections,json,os,random,time,urllib.request,urllib.parse,urllib.error
from review_japan import api,ROOT
def main():
 key=os.environ.get('YAHOO_CLIENT_ID')
 if not key:raise SystemExit('YAHOO_CLIENT_ID missing')
 db=next(d for d in api(ROOT+'?name=reizo-products') if d['name']=='reizo-products')
 path=ROOT+'/'+db['uuid']+'/query'
 prior=json.load(open('prior/japan-followup.json',encoding='utf-8'))
 candidates=prior['remaining']
 rows=[];cursor=''
 while True:
  result=api(path,{'sql':"SELECT jan FROM public_products WHERE category='要確認' AND jan>? ORDER BY jan LIMIT 500",'params':[cursor]})
  if not all(x.get('success') for x in result):raise SystemExit('D1 read failed')
  part=result[0]['results'];rows.extend(x['jan'] for x in part)
  if len(part)<500:break
  cursor=part[-1]['jan']
 pool=sorted(set(rows)&{r['jan'] for r in candidates})
 sample=random.Random(20261130).sample(pool,min(100,len(pool)))
 stats=collections.Counter();stats['sample_size']=len(sample)
 for jan in sample:
  time.sleep(1.2)
  url='https://shopping.yahooapis.jp/ShoppingWebService/V3/itemSearch?'+urllib.parse.urlencode({'appid':key,'jan_code':jan,'results':10})
  try:
   with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'REIZO connection test'}),timeout=20) as response:data=json.load(response)
  except urllib.error.HTTPError as e:
   stats['http_'+str(e.code)]+=1
   if e.code in (400,401,403,429):break
   continue
  except (OSError,ValueError):stats['network_or_json_error']+=1;continue
  hits=data.get('hits')
  if not isinstance(hits,list):stats['unexpected_response']+=1;continue
  stats['successful_requests']+=1
  if not hits:stats['no_hits']+=1;continue
  stats['has_hits']+=1
  exact=[h for h in hits if str(h.get('janCode',''))==jan]
  if not exact:stats['no_explicit_jan_match']+=1;continue
  stats['exact_jan_match']+=1
  genres={str(h.get('genreCategory',{}).get('id')) for h in exact if isinstance(h.get('genreCategory'),dict) and h['genreCategory'].get('id')}
  if genres:stats['exact_match_with_genre']+=1
  if len(genres)==1 and all(isinstance(h.get('genreCategory'),dict) and h['genreCategory'].get('id') for h in exact):stats['consistent_genre']+=1
  elif len(genres)>1:stats['conflicting_genres']+=1
 print('AGGREGATE ONLY',json.dumps(dict(stats),sort_keys=True),flush=True)
 if stats['successful_requests']==0:raise SystemExit('No successful API requests')
 if stats['successful_requests']!=len(sample):raise SystemExit('Sample incomplete')
if __name__=='__main__':main()
