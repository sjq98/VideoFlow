"""VideoFlow single-user loopback service and persistent export queue."""
import os,sys,sqlite3,threading,contextlib,time,json,zipfile,tempfile,re,io,webbrowser,logging
from media import DATA,CACHE,ROOT,track
from products import SAMPLES,UPLOAD,uid,examples,product,parse_sheet,match_images,clean_image,offline,write_copy,image_path
from render import EXPORTS,encode,TEMP
from flask import Flask,jsonify,request,send_file,abort
from werkzeug.exceptions import HTTPException
from waitress import create_server
from PIL import Image

PORT=int(os.getenv('VF_PORT','7821'))
app=Flask(__name__)
app.config.update(MAX_CONTENT_LENGTH=128*1024**2,MAX_FORM_PARTS=150)
app.json.ensure_ascii=False
signal=threading.Event()
DB=DATA/'workspace.db'
logging.basicConfig(format='%(levelname)s %(message)s',level=logging.WARNING)
def dumps(d):return json.dumps(d,ensure_ascii=False)

@contextlib.contextmanager
def db(edit=False):
    con=sqlite3.connect(DB,timeout=12)
    con.row_factory=sqlite3.Row
    try:
        if edit:con.execute('BEGIN IMMEDIATE')
        yield con
        con.commit()
    except Exception:
        con.rollback();raise
    finally:con.close()

def add(con,scope,p):
    row=dict(p,id=uid(),scope=scope,rev=1)
    con.execute('INSERT INTO products VALUES (?,?,?,?)',(row['id'],scope,row['sku'].casefold(),dumps(row)))
    return row
def all_products(con,scope):
    return [json.loads(r[0]) for r in con.execute('SELECT body FROM products WHERE scope=? ORDER BY rowid',(scope,))]
def get(con,pid):
    r=con.execute('SELECT body FROM products WHERE id=?',(pid,)).fetchone()
    if not r:raise ValueError('商品已移除，请刷新列表')
    return json.loads(r[0])
def save(con,old,new):
    row=dict(new,id=old['id'],scope=old['scope'],rev=old['rev']+1)
    con.execute('UPDATE products SET sku=?,body=? WHERE id=?',(row['sku'].casefold(),dumps(row),old['id']))
    return row
def init():
    with db(True) as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS products(id TEXT PRIMARY KEY, scope TEXT, sku TEXT, body TEXT, UNIQUE(scope,sku));
        CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,pid TEXT,batch TEXT,created REAL,state TEXT,progress INTEGER,note TEXT,filename TEXT,snapshot TEXT);
        CREATE TABLE IF NOT EXISTS prefs(key TEXT PRIMARY KEY);
        UPDATE jobs SET state='queued',progress=0,note='恢复排队' WHERE state='running';
        """)
        if not con.execute('SELECT 1 FROM prefs').fetchone():
            con.execute("INSERT INTO prefs VALUES ('seeded')")
            for p in examples():add(con,'demo',p)
        for row in con.execute("SELECT id,filename FROM jobs WHERE state='done'"):
            if not (EXPORTS/row['filename']).is_file():con.execute("UPDATE jobs SET state='failed',note='输出文件缺失，可重试' WHERE id=?",(row['id'],))

def job_view(row):
    p=json.loads(row['snapshot'])
    return dict({k:row[k] for k in row.keys() if k!='snapshot'},**{k:p[k] for k in ['name','sku','style','lang','image','scope','rev']})
def jobs(con):
    return [job_view(r) for r in con.execute('SELECT * FROM jobs ORDER BY rowid DESC')]
def enqueue(con,batch,p):
    con.execute("INSERT INTO jobs VALUES(?,?,?,?,'queued',0,'等待中','',?)",(uid(),p['id'],batch,time.time(),dumps(p)))
def do_one():
    with db(True) as con:
        row=con.execute("SELECT * FROM jobs WHERE state='queued' ORDER BY rowid LIMIT 1").fetchone()
        if not row:return False
        jid=row['id'];con.execute("UPDATE jobs SET state='running',note='准备中' WHERE id=?",(jid,))
    def report(n,msg,state='running',file=''):
        with db(True) as con:
            con.execute('UPDATE jobs SET state=?,progress=?,note=?,filename=? WHERE id=?',(state,n,msg,file,jid))
    try:
        file=encode(json.loads(row['snapshot']),jid,report)
        report(100,'已完成','done',file)
    except Exception as e:
        msg=str(e) if type(e) is ValueError else f'渲染失败（{type(e).__name__}），请检查 Chrome、FFmpeg 和磁盘后重试'
        report(0,msg,'failed')
    return True

def worker():
    while True:
        try:
            if do_one():continue
        except sqlite3.Error:logging.warning('Queue lock unavailable. Retrying.')
        signal.wait(1.5);signal.clear()

@app.before_request
def guard():
    if request.host not in (f'127.0.0.1:{PORT}',f'localhost:{PORT}'):abort(403)
    if request.method not in ('GET','HEAD') and (request.headers.get('X-VideoFlow')!='1' or request.headers.get('Origin',request.host_url[:-1])!=request.host_url[:-1]):abort(403)
@app.after_request
def headers(r):
    r.headers['X-Content-Type-Options']='nosniff'
    r.headers['Content-Security-Policy']="default-src 'self'; img-src 'self' blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"
    if request.path.startswith('/api/'):r.headers['Cache-Control']='no-store'
    return r
@app.errorhandler(Exception)
def failure(e):
    if isinstance(e,HTTPException):return jsonify(error={403:'仅支持本机访问',413:'本批上传超过 128 MB，请分批导入',404:'文件不存在或已移除'}.get(e.code,'请求无效')),e.code
    if isinstance(e,sqlite3.IntegrityError):return jsonify(error='SKU 已存在，请换一个编号'),409
    if type(e) is ValueError:return jsonify(error=str(e)),400
    logging.warning('Request failed with %s',type(e).__name__)
    return jsonify(error='操作失败，请检查输入和本地运行环境后重试'),500
@app.get('/')
def index():return send_file(ROOT/'static/index.html')
@app.get('/api/health')
def health():return jsonify(service='VideoFlow')
@app.get('/api/state')
def state():
    with db() as con:return jsonify(mine=all_products(con,'mine'),demo=all_products(con,'demo'),jobs=jobs(con),llm=bool(os.getenv('VF_LLM_MODEL') and os.getenv('VF_LLM_URL')))
@app.get('/api/jobs')
def status():
    with db() as con:return jsonify(jobs=jobs(con))
@app.post('/api/examples')
def demo():
    with db(True) as con:
        existing={p['sku'].casefold() for p in all_products(con,'demo')}
        added=[add(con,'demo',p) for p in examples() if p['sku'].casefold() not in existing]
        return jsonify(added=len(added))
@app.get('/samples/<name>')
def sample(name):
    if name not in ('template.xlsx','template.csv','catalog.csv','catalog.xlsx'):abort(404)
    return send_file(SAMPLES/name,as_attachment=True)
@app.post('/api/import')
def load():
    files=request.files.getlist('images')
    if len(files)>100:raise ValueError('一次最多选 100 张图片')
    f=request.files.get('sheet')
    rows,issues=parse_sheet(f) if f else ([],[])
    if not f and not files:raise ValueError('请至少选择一份表格或图片')
    with db() as con:
        current=all_products(con,'mine')
    known={p['sku'].casefold() for p in current}
    accepted=[]
    for n,p in rows:
        code=p['sku'].casefold()
        if code in known:issues.append(f"第 {n} 行 · 重复 SKU {p['sku']}，已保留原商品");continue
        known.add(code);accepted.append(p)
    candidates=accepted if f else [p for p in current if not p['image']]
    changed,errors=match_images(candidates,files);issues.extend(errors)
    mapping={p['sku']:p for p in changed}
    with db(True) as con:
        inserted=[]
        for p in accepted:
            try:inserted.append(add(con,'mine',mapping.get(p['sku'],p)))
            except sqlite3.IntegrityError:issues.append(p['sku']+' · 重复，未导入')
        if not f:
            for p in changed:
                old=get(con,p['id'])
                if old['rev']!=p['rev']:raise ValueError('有商品已更新，请刷新后再匹配')
                save(con,old,p)
    return jsonify(added=len(inserted),matched=len(changed),missing=sum(not p['image'] for p in inserted),issues=issues,ids=[p['id'] for p in inserted or changed])
@app.post('/api/image')
def image_upload():return jsonify(image=clean_image(request.files['image']))
@app.get('/images/<key>')
def image(key):
    path=image_path(key)
    if not path.is_file():abort(404)
    if request.args.get('thumb'):
        dest=CACHE/('thumb-'+key+'.jpg')
        if not dest.exists():
            with Image.open(path) as im:
                im.thumbnail((320,400),Image.Resampling.LANCZOS)
                bg=Image.new('RGB',im.size,'#f2f1eb');bg.paste(im,mask=im.getchannel('A') if im.mode=='RGBA' else None)
                buf=io.BytesIO();bg.save(buf,'JPEG',quality=90);dest.write_bytes(buf.getvalue())
        path=dest
    return send_file(path,max_age=3600)
@app.post('/api/save')
def update():
    body=request.get_json();new=product(body)
    with db(True) as con:
        old=get(con,body['id'])
        if old['rev']!=body.get('rev'):raise ValueError('此商品已在别处更新，请刷新后重新编辑')
        return jsonify(item=save(con,old,new))
@app.post('/api/delete')
def delete():
    body=request.get_json()
    with db(True) as con:
        old=get(con,body['id'])
        if old['rev']!=body['rev']:raise ValueError('此商品已更新，请刷新')
        con.execute('DELETE FROM products WHERE id=?',(old['id'],))
    return jsonify(ok=True)
@app.post('/api/copy')
def copy():
    body=request.get_json();p=body['item']
    return jsonify(text=write_copy(p) if body.get('ai') else offline(p))
@app.post('/api/audio')
def audio():return jsonify(track(product(request.get_json())))
@app.get('/audio/<key>')
def sound(key):
    if not re.fullmatch('[a-f0-9]{32}',key) or not (CACHE/(key+'.wav')).exists():abort(404)
    return send_file(CACHE/(key+'.wav'))
@app.post('/api/export')
def export():
    ids=list(dict.fromkeys(request.get_json()['ids']))
    if not 1<=len(ids)<=100:raise ValueError('请勾选 1 至 100 件商品')
    batch=uid()
    with db(True) as con:
        for pid in ids:
            p=get(con,pid);enqueue(con,batch,p)
    signal.set();return jsonify(batch=batch,count=len(ids))
@app.post('/api/retry')
def retry():
    jid=request.get_json()['id']
    with db(True) as con:
        old=con.execute("SELECT * FROM jobs WHERE id=? AND state='failed'",(jid,)).fetchone()
        if not old:raise ValueError('任务已更新，请刷新')
        p=get(con,old['pid'])
        con.execute("UPDATE jobs SET state='queued',progress=0,note='重试中',snapshot=? WHERE id=?",(dumps(p),jid))
    signal.set();return jsonify(ok=True)
@app.post('/api/remove-job')
def remove_job():
    with db(True) as con:
        row=con.execute('SELECT * FROM jobs WHERE id=?',(request.get_json()['id'],)).fetchone()
        if not row or row['state']=='running':raise ValueError('渲染中的任务无法移除')
        con.execute('DELETE FROM jobs WHERE id=?',(row['id'],))
    return jsonify(ok=True)
@app.get('/video/<jid>')
def video(jid):
    with db() as con:r=con.execute("SELECT filename FROM jobs WHERE state='done' AND id=?",(jid,)).fetchone()
    if not r or not (EXPORTS/r[0]).is_file():abort(404)
    return send_file(EXPORTS/r[0],as_attachment='download' in request.args)
@app.get('/zip/<batch>')
def archive(batch):
    with db() as con:rows=con.execute("SELECT filename FROM jobs WHERE state='done' AND batch=?",(batch,)).fetchall()
    if not rows:abort(404)
    tmp=tempfile.SpooledTemporaryFile(max_size=1024*1024*8,dir=TEMP)
    try:
        with zipfile.ZipFile(tmp,'w') as z:
            for row in rows:
                f=EXPORTS/row[0]
                if not f.exists():abort(404)
                z.write(f,f.name)
                if f.with_suffix('.srt').exists():z.write(f.with_suffix('.srt'),f.with_suffix('.srt').name)
        tmp.seek(0);return send_file(tmp,as_attachment=True,download_name=f'VideoFlow-{batch[:8]}.zip',mimetype='application/zip')
    except Exception:tmp.close();raise

if __name__=='__main__':
    url=f'http://127.0.0.1:{PORT}/'
    # Default SO_REUSEADDR can allow a second Windows process to steal this listener.
    import socket
    listener=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    if hasattr(socket,'SO_EXCLUSIVEADDRUSE'):
        listener.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
    try:
        listener.bind(('127.0.0.1',PORT))
    except OSError:
        listener.close()
        import urllib.request
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(url+'api/health',timeout=3) as r:
            if json.loads(r.read(256)).get('service')!='VideoFlow':raise
        print('VideoFlow is already running at '+url,flush=True)
        if '--open' in sys.argv:webbrowser.open(url)
    else:
        listener.listen(128)
        server=create_server(app,sockets=[listener],threads=6,max_request_body_size=130*1024**2)
        init();threading.Thread(target=worker,daemon=True).start()
        print('VideoFlow   '+url,flush=True)
        if '--open' in sys.argv:webbrowser.open(url)
        server.run()
