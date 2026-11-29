#!/usr/bin/env python3
"""Read official Open Food Facts JSONL(.gz), output separate ODbL SQL dataset.
No network writes; run with a downloaded official bulk export."""
import argparse,gzip,json,re,sys
def valid(j):
    return bool(re.fullmatch(r'\d{8}|\d{13}',j)) and sum(int(x)*(1 if i%2==0 else 3) for i,x in enumerate(reversed(j)))%10==0
def extract(p):
    countries=p.get('countries_tags') or []
    if 'en:japan' not in countries: return None
    j=str(p.get('code',''))
    if len(j)==12:j='0'+j
    if not valid(j):return None
    n=p.get('product_name_ja') or p.get('product_name') or ''
    if not isinstance(n,str):return None
    n=' '.join(n.split())[:120]
    if not n:return None
    return j,n,''
def quote(s):return "'"+s.replace("'","''")+"'"
def run(source,dest,limit):
    seen=set()
    with (gzip.open(source,'rt',encoding='utf-8') if source.endswith('.gz') else open(source,encoding='utf-8')) as f,open(dest,'w',encoding='utf-8') as out:
        out.write("CREATE TABLE IF NOT EXISTS public_products (jan TEXT PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL DEFAULT '');\n")
        for line in f:
            try:r=extract(json.loads(line))
            except (ValueError,TypeError,AttributeError):continue
            if not r or r[0] in seen:continue
            seen.add(r[0]);out.write("INSERT INTO public_products (jan,name,category) VALUES ("+','.join(map(quote,r))+") ON CONFLICT(jan) DO NOTHING;\n")
            if len(seen)>=limit:break
    return len(seen)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('output');p.add_argument('--limit',type=int,default=10000);a=p.parse_args()
    if not 1<=a.limit<=10000:p.error('limit must be 1..10000')
    print('Selected',run(a.source,a.output,a.limit),'products')
