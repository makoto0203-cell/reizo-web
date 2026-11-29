import argparse,collections,gzip,json,re,sqlite3,unicodedata
from import_off import valid,quote
RULES=[
('酒類',r'alcoholic-beverages|beers|wines|spirits|sakes|whiskies|liqueurs',r'ビール|発泡酒|焼酎|日本酒|ワイン|ウイスキー|チューハイ|ハイボール|\b(?:beer|wine|whisky|whiskey|vodka|sake|liqueur|bière|vin rouge)\b'),
('アイス・冷凍食品',r'ice-creams|ice-cream|frozen-desserts|frozen-foods|sorbets',r'冷凍|アイスクリーム|ジェラート|シャーベット|\b(?:ice cream|sorbet|gelato|frozen|glace)\b'),
('健康食品',r'dietary-supplements|food-supplements|protein-powders|vitamins',r'サプリメント|プロテインパウダー|栄養補助|青汁|\b(?:supplement|protein powder|multivitamin)\b'),
('お菓子・デザート',r'confectioner|chocolat|candies|biscuits|cookies|sweet-snacks|salty-snacks|crisps|chips|cakes|pastries|desserts|puddings|popcorn|crackers|chewing-gum',r'チョコ|クッキー|ビスケット|ポテトチップ|せんべい|煎餅|グミ|キャンディ|飴|ガム|ケーキ|プリン|大福|羊羹|スナック|かりんとう|ポップコーン|\b(?:chocolate|cookie|biscuit|candy|chips|cake|wafer|popcorn|cracker|bonbon|gaufre)\b'),
('調味料・油',r'condiments|seasonings|sauces|spices|herbs|vinegars|oils|dressings|mayonnaises|mustards|salt|sugars|sweeteners|broths|bouillons|curry-pastes|furikake',r'醤油|しょうゆ|味噌|みそ|マヨネーズ|ドレッシング|ケチャップ|ソース|ふりかけ|だし|調味料|食用油|オリーブオイル|ごま油|砂糖|みりん|香辛料|カレールウ|カレールー|\b(?:seasoning|sauce|vinegar|oil|mayonnaise|mustard|salt|sugar|bouillon|spice|dressing|furikake|miso paste)\b'),
('飲料',r'non-alcoholic-beverages|waters|juices|soft-drinks|teas|coffees|plant-based-milks|plant-milks|soy-milks|energy-drinks|beverages',r'ジュース|コーヒー|紅茶|緑茶|麦茶|烏龍茶|炭酸水|飲料|豆乳|スポーツドリンク|ラムネ飲料|\b(?:juice|coffee|tea|water|soda|drink|soymilk|cola|beverage|jus|café)\b'),
('乳製品・卵',r'dairies|milks|yogurt|yoghurt|cheeses|butters|creams|eggs|fermented-milk',r'牛乳|ヨーグルト|チーズ|バター|生クリーム|練乳|鶏卵|\b(?:milk|yogurt|yoghurt|cheese|butter|egg|fromage|lait|beurre)\b'),
('惣菜・即席食品',r'meals|ready-meals|prepared-meals|soups|instant-noodles|sandwiches|pizzas|dumplings|curries|instant-foods',r'弁当|惣菜|即席|カップ麺|カップラーメン|レトルト|餃子|焼売|シュウマイ|ピザ|サンドイッチ|スープ|カレーライス|味噌汁|みそ汁|\b(?:soup|instant noodles|ready meal|pizza|sandwich|dumpling|curry|ramen)\b'),
('肉・魚・加工品',r'meats|poultry|fish|seafood|shellfish|sausages|hams|bacon|charcuteries|pates|surimi|meat-products',r'牛肉|豚肉|鶏肉|ベーコン|ウインナー|ウィンナー|ソーセージ|ハム|サラミ|ツナ|まぐろ|マグロ|鮭|サーモン|さば|サバ|いわし|ちくわ|かまぼこ|唐揚げ|\b(?:beef|pork|chicken|fish|tuna|salmon|ham|bacon|sausage|spam|thon|maquereau|pâté|viande)\b'),
('主食・麺・パン',r'breads|pastas|noodles|rices|cereals|flours|breakfast-cereals|oats|grains|cereal-products|quinoas',r'食パン|パン|うどん|そば|蕎麦|そうめん|パスタ|スパゲッティ|玄米|白米|ごはん|ご飯|おにぎり|オートミール|小麦粉|シリアル|\b(?:bread|pasta|noodle|rice|oats|quinoa|flour|cereal|pain|riz|spaghetti)\b'),
('野菜・果物・豆類',r'vegetables|fruits|legumes|pulses|nuts|seeds|mushrooms|tofu|soy-products|seaweeds|jams|fruit-preserves',r'野菜|果物|りんご|リンゴ|バナナ|みかん|いちご|トマト|じゃがいも|キャベツ|豆腐|納豆|大豆|海苔|のり|わかめ|ナッツ|きのこ|ジャム|\b(?:fruit|vegetable|apple|banana|tomato|potato|beans|tofu|nuts|mushroom|seaweed|ananas|pineapple|légumes|jam)\b'),
('日用品・その他',r'non-food-products|pet-food|cosmetics|cleaning-products',r'洗剤|シャンプー|歯磨き粉|ペットフード|\b(?:detergent|shampoo|pet food|toothpaste)\b')]
def norm(v):return unicodedata.normalize('NFKC',str(v or '')).casefold()
def classify(p,name):
    tags=p.get('categories_tags') or []
    # Match common taxonomy families even when tags use singular or composite labels.
    broad=[
      ('お菓子・デザート',r'confiserie|confection|chocolate|sweet-snack|biscuit|cookie|candy|cake|snack|wafer|dessert|cracker|chips|crisps'),
      ('アイス・冷凍食品',r'ice-cream|frozen|sorbet'),
      ('酒類',r'alcoholic-beverage|beer|wine|sake|whisky|liqueur|spirits'),
      ('飲料',r'beverage|juice|coffee|tea|soft-drink|mineral-water'),
      ('乳製品・卵',r'dairy|dairies|milk|cheese|yogurt|yoghurt|butter|egg'),
      ('調味料・油',r'condiment|seasoning|sauce|spice|vinegar|oil|dressing|mayonnaise'),
      ('惣菜・即席食品',r'prepared|ready-meal|meal|soup|instant|sandwich|pizza'),
      ('肉・魚・加工品',r'meat|poultry|fish|seafood|sausage|ham|bacon'),
      ('主食・麺・パン',r'bread|pasta|noodle|rice|cereal|flour|grain'),
      ('野菜・果物・豆類',r'vegetable|fruit|legume|pulse|nut|seed|mushroom|tofu|seaweed')]
    # Avoid broad ancestors until after specific tag and name matching.
    # Specific taxonomy tags first, ignoring broad ancestors when possible.
    for tag in reversed(tags):
        t=norm(tag).split(':',1)[-1]
        if t in ('beverages','plant-based-foods','plant-based-foods-and-beverages','foods','cereals-and-potatoes','snacks','dairies'):continue
        for cat,pattern,_ in RULES:
            if re.search(r'^(?:'+pattern+r')(?:$|-)',t):return cat,'taxonomy'
    names=' '.join(norm(p.get(k)) for k in ('product_name_ja','product_name','product_name_en','generic_name_ja','generic_name','generic_name_en'))+' '+norm(name)
    for cat,_,pattern in RULES:
        if re.search(pattern,names):return cat,'name'
    for tag in reversed(tags):
        t=norm(tag).split(':',1)[-1]
        if t in ('plant-based-foods-and-beverages','plant-based-foods','foods','cereals-and-potatoes'):continue
        for cat,pattern in broad:
            if cat=='酒類' and 'non-alcoholic' in t:continue
            if re.search(r'(?:^|-)('+pattern+r')(?:s|$|-)',t):return cat,'taxonomy'
    extra=[
      ('お菓子・デザート',r'菓子|饅頭|まんじゅう|どら焼|餅菓子|ゼリー|キャラメル|ポッキー|じゃがりこ|ハイチュウ|キットカット|おかき|あられ|グラノーラバー|もち菓子|カステラ|ワッフル|マシュマロ|クレープ|バウム|タルト|糖果|饼干|巧克力|과자|초콜릿|gâteau|biscotto|galleta|caramel|gummy|pretzel|nougat|mochi|dorayaki|pocky'),
      ('飲料',r'お茶|珈琲|ミルクティー|抹茶ラテ|カフェラテ|飲む|サイダー|ポカリ|アクエリアス|飲品|果汁|飲料|咖啡|음료|커피|녹차|boisson|té verde|matcha latte|kombucha|espresso'),
      ('主食・麺・パン',r'ラーメン|焼そば|焼きそば|焼きうどん|中華麺|袋麺|つけ麺|米粉|強力粉|薄力粉|もち米|餅米|雑穀|食パン|ロールパン|麵|面条|米饭|麵包|面包|라면|국수|빵|udon|soba|somen|yakisoba|baguette|croissant|farine'),
      ('調味料・油',r'つゆ|たれ|タレ|ぽん酢|ポン酢|めんつゆ|白だし|鰹節|胡椒|こしょう|七味|わさび|からし|山椒|ラー油|酢|味付けの素|调味|醬油|酱油|간장|고추장|ponzu|shoyu|mirin|wasabi|sesame oil'),
      ('惣菜・即席食品',r'おでん|鍋の素|炊き込みご飯の素|お茶漬け|麻婆|シチュー|雑炊|リゾット|ミートボール|ハンバーグ|焼き鳥|肉まん|春巻|コロッケ|볶음|만두|gyoza|shumai|tempura|risotto'),
      ('肉・魚・加工品',r'鶏むね|ささみ|豚バラ|豚ロース|牛バラ|鯖|鰯|鰹|鯛|鰻|うなぎ|しらす|かに|カニ|えび|エビ|海老|いか|イカ|たこ|タコ|貝柱|明太子|たらこ|さつま揚げ|魚肉|鱼|鸡肉|猪肉|牛肉|생선|참치|shrimp|prawn|sardine|mackerel|octopus|squid'),
      ('乳製品・卵',r'乳飲料|発酵乳|脱脂粉乳|粉ミルク|カマンベール|モッツァレラ|クリームチーズ|酸奶|奶酪|우유|치즈|yaourt|kefir|mozzarella'),
      ('野菜・果物・豆類',r'枝豆|厚揚げ|油揚げ|こんにゃく|蒟蒻|ひじき|昆布|もずく|椎茸|しいたけ|梅干|漬物|たくあん|キムチ|ピクルス|アーモンド|くるみ|落花生|胡桃|豆腐|蔬菜|김치|두부|edamame|natto|kimchi|pickles|almond|walnut|peanut')]
    for cat,pattern in extra:
        if re.search(pattern,names):return cat,'name'
    desc=' '.join(norm(p.get(k)) for k in ('categories','categories_hierarchy','generic_name','generic_name_ja'))
    for cat,tag,pattern in RULES:
        if re.search(pattern,desc) or re.search(tag,desc):return cat,'description'
    # Ingredients alone cannot establish a finished product's category.
    ing=norm(p.get('ingredients_text') or p.get('ingredients_text_ja'))
    if re.fullmatch(r'(?:牛乳|生乳|milk|水|water|砂糖|sugar|食塩|salt|米|rice)[。.\s]*',ing):
        for cat,_,pattern in RULES:
            if re.search(pattern,ing):return cat,'single ingredient'
    return '未分類','review'
def main():
    a=argparse.ArgumentParser();a.add_argument('source');a.add_argument('existing');a.add_argument('sql');a.add_argument('report');args=a.parse_args()
    rows=json.load(open(args.existing));targets={r['jan']:r for r in rows};best={}
    with gzip.open(args.source,'rt',encoding='utf-8') as f:
        for line in f:
            try:p=json.loads(line);j=str(p.get('code',''));j='0'+j if len(j)==12 else j
            except (ValueError,TypeError,AttributeError):continue
            if j not in targets:continue
            c,method=classify(p,targets[j]['name'])
            rank={'taxonomy':4,'name':3,'description':2,'single ingredient':1,'review':0}[method]
            if j not in best or rank>best[j][2]:best[j]=(c,method,rank)
    counts=collections.Counter();methods=collections.Counter();report=[]
    with open(args.sql,'w',encoding='utf-8') as out:
        for j,r in sorted(targets.items()):
            c,m,_=best.get(j,(*classify({},r['name']),0))
            counts[c]+=1;methods[m]+=1
            out.write('UPDATE public_products SET category='+quote(c)+' WHERE jan='+quote(j)+' AND (category IS NULL OR category IN (\'\',\'未分類\'));\n')
            report.append(dict(jan=j,name=r['name'],category=c,method=m))
    json.dump(report,open(args.report,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    print('Matched source:',len(best),'of',len(targets));print('Categories:',json.dumps(counts,ensure_ascii=False));print('Methods:',json.dumps(methods,ensure_ascii=False))
    assert len(report)==len(targets)>0
if __name__=='__main__':main()
