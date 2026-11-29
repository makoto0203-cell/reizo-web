// Public ODbL dataset only. Never export REIZO contributions or inventory.
export async function onRequestGet({env,request}){
  const headers={'Content-Type':'application/json; charset=utf-8','Cache-Control':'public, max-age=3600','X-Content-Type-Options':'nosniff'};
  if(!env.DB)return Response.json({error:'DB unavailable'},{status:503});
  const cursor=new URL(request.url).searchParams.get('after')||'';
  if(cursor&&!/^\d{8,13}$/.test(cursor))return Response.json({error:'invalid cursor'},{status:400});
  try{
    const {results}=await env.DB.prepare('SELECT jan,name,category FROM public_products WHERE jan>? ORDER BY jan LIMIT 1000').bind(cursor).all();
    const next=results.length===1000?results.at(-1).jan:null;
    const nextUrl=next?'/api/public-products?after='+encodeURIComponent(next):null;
    return new Response(JSON.stringify({source:'Open Food Facts and contributors',source_url:'https://world.openfoodfacts.org/data',license:'ODbL 1.0',license_url:'https://opendatacommons.org/licenses/odbl/1-0/',next:nextUrl,products:results}),{headers});
  }catch{return Response.json({error:'temporarily unavailable'},{status:503});}
}