export const CATEGORIES=['肉・魚・加工品','野菜・果物・豆類','乳製品・卵','主食・麺・パン','調味料・油','惣菜・即席食品','アイス・冷凍食品','お菓子・デザート','飲料','酒類','健康食品','日用品・その他','要確認'];
export const concrete=c=>CATEGORIES.includes(c)&&c!=='要確認';
const norm=s=>String(s||'').normalize('NFKC').toLowerCase().trim();
const rules=[
['飲料',/カフェ[オォ]レ|カフェラテ|コーヒー飲料|レモンティー|(?:^|\s)(?:café au lait|cafe au lait|black boss|coca.cola|green tea|oolong tea)(?:$|\s)/u,['coffees','coffee-drinks','teas','soft-drinks','fruit-juices','mineral-waters','colas','non-alcoholic-beverages']],
['乳製品・卵',/牛乳|ヨーグルト|ブッラータ|(?:^|\s)burrata(?:$|\s)/u,['milks','cow-milks','cheeses','yogurts','yoghurts','eggs','fermented-milks']],
['調味料・油',/しょうゆ|醤油|オリーブオイル|コチュジャン|(?:^|\s)(?:soy sauce|olive oil|fish sauce)(?:$|\s)/u,['soy-sauces','olive-oils','vinegars','mayonnaises','fish-sauces']],
['惣菜・即席食品',/ボンカレー|レトルトカレー|カップ麺|辛ラーメン|(?:^|\s)shin ramyun(?:$|\s)/u,['instant-noodles','ready-meals','prepared-meals']],
['アイス・冷凍食品',/アイスクリーム|氷菓|冷凍食品|(?:^|\s)ice cream(?:$|\s)/u,['ice-creams','sorbets','frozen-foods']],
['野菜・果物・豆類',/豆腐|とうふ|納豆|(?:^|\s)tofu(?:$|\s)/u,['tofu','fresh-fruits','fresh-vegetables','lentils']],
['肉・魚・加工品',/かまぼこ|ソーセージ|(?:^|\s)crab sticks(?:$|\s)/u,['sausages','surimi','hams','bacon','fish-fillets']],
['お菓子・デザート',/クッキー|キャンディ|チョコレート|(?:^|\s)cookies?(?:$|\s)/u,['chocolates','cookies','biscuits','candies','cakes']],
['主食・麺・パン',/食パン|(?:^|\s)spaghetti(?:$|\s)/u,['breads','pastas','rices','flours']],
['酒類',/ビール|ウイスキー|(?:^|\s)(?:beer|whisky|wine)(?:$|\s)/u,['beers','wines','whiskies','vodkas']],
['健康食品',/サプリメント/u,['dietary-supplements','food-supplements']],
['日用品・その他',/シャンプー|歯磨き粉/u,['shampoos','toothpastes','laundry-detergents']]];
export function categoryCandidate(name,tags=[]){const n=norm(name);if(/風味|味の|クッキー|チョコ|ケーキ|キャンディ|グミ|アイス|プリン|ゼリー|flavou?r|candy|cookie|cake|chocolate|ice cream/.test(n)&&/カフェ|コーヒー|牛乳|茶|coffee|tea|milk/.test(n))return '要確認';const t=new Set(Array.isArray(tags)?tags.map(x=>norm(x).replace(/^en:/,'')):[]);const hits=rules.filter(([c,p,ts])=>p.test(n)||ts.some(x=>t.has(x))).map(r=>r[0]);return hits.length===1?hits[0]:'要確認';}
