import {isValidJan} from '../../js/jan.js';
import {concrete} from '../../v2/categories.js';
const json=(data,status=200)=>Response.json(data,{status,headers:{'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}});
export async function onRequest({request,env}){
 try{
  if(!env.DB)return json({error:'DB unavailable'},503);
  if(request.method==='GET'){
   const jan=new URL(request.url).searchParams.get('jan');
   if(!jan||!isValidJan(jan))return json({error:'invalid JAN'},400);
   let product=await env.DB.prepare('SELECT jan,name,category FROM products WHERE jan=?').bind(jan).first();
   if(product&&concrete(product.category))return json({product,source:'reizo'});
   const publicProduct=await env.DB.prepare('SELECT jan,name,category FROM public_products WHERE jan=?').bind(jan).first();
   const base=product||publicProduct;let suggestion=null;
   try{suggestion=await env.DB.prepare('SELECT category FROM category_contributions WHERE jan=?').bind(jan).first();}catch(e){console.warn('category contributions unavailable');}
   const category=concrete(base?.category)?base.category:concrete(suggestion?.category)?suggestion.category:base?.category||'';
   return json({product:base?{...base,category}:null,source:product?'reizo':publicProduct?'openfoodfacts':null,...(!base&&concrete(suggestion?.category)?{category}:{} )});
  }
  if(request.method==='POST'){
   if(request.headers.get('Origin')!==new URL(request.url).origin)return json({error:'origin'},403);
   if(!request.headers.get('Content-Type')?.startsWith('application/json'))return json({error:'content type'},415);
   const reader=request.body?.getReader();if(!reader)return json({error:'body'},400);
   let size=0;const decoder=new TextDecoder();let raw='';while(true){const {done,value}=await reader.read();if(done)break;size+=value.byteLength;if(size>2048){await reader.cancel();return json({error:'too large'},413);}raw+=decoder.decode(value,{stream:true});}raw+=decoder.decode();
   let p;try{p=JSON.parse(raw);}catch{return json({error:'invalid JSON'},400);}
   if(p?.kind==='category'){
    if(typeof p.jan!=='string'||!isValidJan(p.jan)||!concrete(p.category))return json({error:'invalid category'},400);
    // First confirmed user observation wins; never overwrite public or shared product categories.
    await env.DB.prepare('CREATE TABLE IF NOT EXISTS category_contributions (jan TEXT PRIMARY KEY, category TEXT NOT NULL)').run();
    await env.DB.prepare('INSERT INTO category_contributions (jan,category) VALUES (?,?) ON CONFLICT(jan) DO NOTHING').bind(p.jan,p.category).run();
    return json({ok:true});
   }
   if(!p||typeof p.jan!=='string'||!isValidJan(p.jan)||typeof p.name!=='string'||typeof p.category!=='string')return json({error:'invalid product'},400);
   const name=p.name.trim(),category=p.category.trim();
   if(!name||name.length>120||category.length>60||name==='未登録商品'||/[\x00-\x1f\x7f]/.test(name+category))return json({error:'invalid text'},400);
   await env.DB.prepare('INSERT INTO products (jan,name,category) VALUES (?,?,?) ON CONFLICT(jan) DO NOTHING').bind(p.jan,name,category).run();
   return json({ok:true});
  }
  return json({error:'method'},405);
 }catch(e){console.error('product API',e);return json({error:'temporarily unavailable'},503);}
}