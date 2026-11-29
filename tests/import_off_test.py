import importlib.util,json,tempfile,sqlite3,pathlib
s=importlib.util.spec_from_file_location('seed','scripts/import_off.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
with tempfile.TemporaryDirectory() as t:
 p=pathlib.Path(t);src=p/'data.jsonl';dest=p/'seed.sql'
 items=[{'code':'4006381333931','countries_tags':['en:japan'],'product_name_ja':"試験'食品"},{'code':'4006381333931','countries_tags':['en:japan'],'product_name':'duplicate'},{'code':'123','countries_tags':['en:japan'],'product_name':'bad'},{'code':'4901234567894','countries_tags':['en:france'],'product_name':'foreign'}]
 src.write_text('\n'.join(map(json.dumps,items)),encoding='utf-8')
 assert m.run(str(src),str(dest),100)==1
 db=sqlite3.connect(':memory:');db.executescript(dest.read_text());db.executescript(dest.read_text())
 assert db.execute('select name from public_products').fetchall()==[("試験'食品",)]
 print('seed tests passed')
