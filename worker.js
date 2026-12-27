const fail = (status,error) => Response.json({error},{status})
const escape = s => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;')

function table(rows, local=false) {
  return '<table><tr><th>Name<th>Description<th>Price<th>Stock<th></tr>' +
    rows.map(p => '<tr><td>'+escape(p.name)+'<td>'+escape(p.description)+'<td>'+
      Number(p.price).toFixed(2)+'<td>'+Number(p.stock)+'<td>'+
      (local ? '<button onclick="edit('+p.id+')">Edit</button> <button onclick="removeItem('+p.id+')">Delete</button>' : '')+'</tr>').join('')+'</table>'
}

export default {
 async fetch(req,env) {
  const path = new URL(req.url).pathname
  const source = env.STORE
  const sql = (query,...args) => env.DB.prepare(query).bind(...args)
  const list = async () => (await env.DB.prepare('SELECT * FROM products ORDER BY id').all()).results.map(p=>({...p,source}))
  if(path==='/' && req.method==='GET'){
    let partner = '<p>Partner unavailable. Local products still work.</p>'
    try {
      const res = await env.PARTNER.fetch('https://partner/api/products',{signal:AbortSignal.timeout(3000)})
      if(res.ok) partner = table((await res.json()).products)
    } catch {}
    return new Response(`<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${source}</title><style>
body{max-width:730px;margin:36px auto;padding:0 16px;font:14px Arial;color:#222}
h2{font-size:18px;margin-top:32px}form{display:grid;grid-template-columns:1fr 1fr;gap:8px}
input,button{min-width:0;padding:9px;border:1px solid #bbb;background:white}
button{cursor:pointer}form button{background:#222;color:white}
table{width:100%;border-collapse:collapse;margin-top:15px;overflow-wrap:anywhere}
th,td{text-align:left;padding:8px 4px;border-bottom:1px solid #ddd}
@media(max-width:540px){form{grid-template-columns:1fr}td button{padding:4px}}
</style><h1>${source}</h1><h2>Our products</h2>
<form id="product"><input name="name" placeholder="Name" required maxlength="80">
<input name="description" placeholder="Description" maxlength="250">
<input name="price" placeholder="Price" type="number" min="0" step=".01" required>
<input name="stock" placeholder="Stock" type="number" min="0" required>
<button>Add product</button></form>
${table(await list(),true)}<h2>Partner products</h2>${partner}
<script>
const form=document.querySelector('form'), api='/api/products'
let current=''
async function edit(id){
 const p=await (await fetch(api+'/'+id)).json()
 for(const field of form.querySelectorAll('input')) field.value=p[field.name]
 current='/'+id
 form.querySelector('button').textContent='Save changes'
 form.elements.namedItem('name').focus()
}
async function save(method,path,body){
 const res=await fetch(api+path,{method,headers:{'Content-Type':'application/json'},body})
 if(res.ok) location.reload()
 else alert('Could not save changes')
}
function removeItem(id){if(confirm('Delete product?')) save('DELETE','/'+id)}
form.onsubmit=e=>{
 e.preventDefault()
 const data=Object.fromEntries(new FormData(form))
 data.price=Number(data.price)
 data.stock=Number(data.stock)
 save(current?'PUT':'POST',current,JSON.stringify(data))
}
</script>`,{headers:{'Content-Type':'text/html;charset=utf-8','Cache-Control':'no-store'}})
  }
  const match=path.match(/^\/api\/products(?:\/(\d+))?$/)
  if(!match) return fail(404,'Not found')
  const id=match[1]
  const method=req.method
  let row
  if(method==='GET'){
    if(!id) return Response.json({source,products:await list()})
    row=await sql('SELECT * FROM products WHERE id=?',id).first()
  } else if(method==='DELETE' && id){
    const result=await sql('DELETE FROM products WHERE id=?',id).run()
    return result.meta.changes ? new Response(null,{status:204}) : fail(404,'Not found')
  } else if((method==='POST' && !id)||(method==='PUT' && id)){
    const {name,description='',price,stock}=await req.json().catch(()=>null)||{}
    if(typeof name!=='string'||!name.trim()||name.length>80||typeof description!=='string'||description.length>250||
       !Number.isFinite(price)||price<0||!Number.isSafeInteger(stock)||stock<0) return fail(400,'Invalid product')
    const values=[name.trim(),description,price,stock]
    row=await (id ? sql('UPDATE products SET name=?,description=?,price=?,stock=? WHERE id=? RETURNING *',...values,id)
                  : sql('INSERT INTO products(name,description,price,stock) VALUES(?,?,?,?) RETURNING *',...values)).first()
  } else return fail(405,'Method not allowed')
  return row ? Response.json({...row,source},{status:method==='POST'?201:200}) : fail(404,'Not found')
 }
}
