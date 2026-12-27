import os, sqlite3, requests
from flask import Flask, request, jsonify, render_template_string, redirect, url_for

app = Flask(__name__)
NAME = os.getenv('APP_NAME', 'Umid Marketplace')
DB = os.path.join(os.path.dirname(__file__), 'products.db')
PARTNER = os.getenv('PARTNER_API_URL', 'http://localhost:5002').rstrip('/')

HTML = '''<!doctype html><title>{{ name }}</title><style>*{box-sizing:border-box}body{font-family:Arial,sans-serif;max-width:760px;margin:36px auto;padding:0 18px;background:#fff;color:#222}h1{font-size:28px;font-weight:600;margin-bottom:32px}h2{font-size:18px;font-weight:600;margin:0 0 16px}section{padding:0 0 28px;margin-bottom:30px;border-bottom:1px solid #ddd}.add{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:18px}input{padding:10px;border:1px solid #bbb;font-size:14px}button{padding:10px 14px;background:#222;color:#fff;border:0;font-size:14px;cursor:pointer}table{width:100%;border-collapse:collapse;font-size:14px}td,th{padding:10px 6px;border-bottom:1px solid #e5e5e5;text-align:left}th{font-weight:600}.external{border-bottom:0}.error{color:#a00}@media(max-width:600px){.add{grid-template-columns:1fr}h1{font-size:24px}}</style><h1>{{ name }}</h1><section class="local"><h2>Our products</h2><form class="add" method="post" action="{{ url_for('create') }}"><input name="name" placeholder="Name" required><input name="description" placeholder="Description"><input name="price" type="number" step="0.01" placeholder="Price" required><input name="stock" type="number" placeholder="Stock" required><button>Add product</button></form><table><tr><th>Name</th><th>Description</th><th>Price</th><th>Stock</th><th>Actions</th></tr>{% for p in local %}<tr><td>{{p.name}}</td><td>{{p.description}}</td><td>{{'%.2f'|format(p.price)}}</td><td>{{p.stock}}</td><td><form method="post" action="{{url_for('delete', id=p.id)}}"><button>Delete</button></form></td></tr>{% endfor %}</table></section><section class="external"><h2>Partner products</h2>{% if error %}<p class="error">Partner API unavailable. Local products still work.</p>{% else %}<table><tr><th>Name</th><th>Description</th><th>Price</th><th>Stock</th></tr>{% for p in external %}<tr><td>{{p.name}}</td><td>{{p.description}}</td><td>{{'%.2f'|format(p.price)}}</td><td>{{p.stock}}</td></tr>{% endfor %}</table>{% endif %}</section>'''

def db():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    c.execute('CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,description TEXT,price REAL NOT NULL,stock INTEGER NOT NULL)'); c.commit(); return c
def product(r): return {**dict(r), 'source': NAME}
@app.get('/')
def home():
    local=[product(x) for x in db().execute('SELECT * FROM products ORDER BY id DESC')]
    try: external=requests.get(PARTNER+'/api/products', timeout=3).json().get('products', []); error=None
    except Exception as e: external=[]; error=str(e)
    return render_template_string(HTML,name=NAME,local=local,external=external,error=error)
@app.post('/products')
def create():
    c=db(); c.execute('INSERT INTO products(name,description,price,stock) VALUES(?,?,?,?)',(request.form['name'],request.form.get('description',''),float(request.form['price']),int(request.form['stock']))); c.commit(); return redirect(url_for('home'))
@app.post('/products/<int:id>/delete')
def delete(id): db().execute('DELETE FROM products WHERE id=?',(id,)); db().commit(); return redirect(url_for('home'))
@app.get('/api/products')
def api_list(): return jsonify(source=NAME, products=[product(x) for x in db().execute('SELECT * FROM products ORDER BY id')])
@app.post('/api/products')
def api_create():
    d=request.get_json(); c=db(); cur=c.execute('INSERT INTO products(name,description,price,stock) VALUES(?,?,?,?)',(d['name'],d.get('description',''),float(d['price']),int(d['stock']))); c.commit(); return jsonify(product(c.execute('SELECT * FROM products WHERE id=?',(cur.lastrowid,)).fetchone())),201
@app.get('/api/products/<int:id>')
def api_get(id):
    r=db().execute('SELECT * FROM products WHERE id=?',(id,)).fetchone(); return (jsonify(product(r)) if r else ('Not found',404))
@app.put('/api/products/<int:id>')
def api_update(id):
    d=request.get_json(); c=db(); c.execute('UPDATE products SET name=?,description=?,price=?,stock=? WHERE id=?',(d['name'],d.get('description',''),float(d['price']),int(d['stock']),id)); c.commit(); r=c.execute('SELECT * FROM products WHERE id=?',(id,)).fetchone(); return (jsonify(product(r)) if r else ('Not found',404))
@app.delete('/api/products/<int:id>')
def api_delete(id):
    c=db(); cur=c.execute('DELETE FROM products WHERE id=?',(id,)); c.commit(); return ('',204) if cur.rowcount else ('Not found',404)
if __name__=='__main__': db().close(); app.run(host='0.0.0.0',port=int(os.getenv('PORT','5000')),debug=True)
