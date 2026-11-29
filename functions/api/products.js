import {isValidJan} from '../../js/jan.js';
const json=(data,status=200)=>Response.json(data,{status,headers:{'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}});
export async function onRequest({request,env}){
 try{
  if(!env.DB)return json({error:'DB unavailable'},503);
  if(request.method==='GET'){
   const jan=new URL(request.url).searchParams.get('jan');
   if(!jan||!isValidJan(jan))return json({error:'invalid JAN'},400);
   const product=await env.DB.prepare('SELECT jan,name,category FROM products WHERE jan=?').bind(jan).first();
   if(product)return json({product,source:'reizo'});
   const publicProduct=await env.DB.prepare('SELECT jan,name,category FROM public_products WHERE jan=?').bind(jan).first();
   return json({product:publicProduct||null,source:publicProduct?'openfoodfacts':null});
  }
  if(request.method==='POST'){
   if(request.headers.get('Origin')!==new URL(request.url).origin)return json({error:'origin'},403);
   if(!request.headers.get('Content-Type')?.startsWith('application/json'))return json({error:'content type'},415);
   const reader=request.body?.getReader();if(!reader)return json({error:'body'},400);
   let size=0;const decoder=new TextDecoder();let raw='';while(true){const {done,value}=await reader.read();if(done)break;size+=value.byteLength;if(size>2048){await reader.cancel();return json({error:'too large'},413);}raw+=decoder.decode(value,{stream:true});}raw+=decoder.decode();
   let p;try{p=JSON.parse(raw);}catch{return json({error:'invalid JSON'},400);}
   if(!p||typeof p.jan!=='string'||!isValidJan(p.jan)||typeof p.name!=='string'||typeof p.category!=='string')return json({error:'invalid product'},400);
   const name=p.name.trim(),category=p.category.trim();
   if(!name||name.length>120||category.length>60||name==='未登録商品'||/[\x00-\x1f\x7f]/.test(name+category))return json({error:'invalid text'},400);
   await env.DB.prepare('INSERT INTO products (jan,name,category) VALUES (?,?,?) ON CONFLICT(jan) DO NOTHING').bind(p.jan,name,category).run();
   return json({ok:true});
  }
  return json({error:'method'},405);
 }catch(e){console.error('product API',e);return json({error:'temporarily unavailable'},503);}
}