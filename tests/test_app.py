import os,sys,unittest,threading,io,json,tempfile,csv,zipfile,sqlite3,time
from http.server import HTTPServer,BaseHTTPRequestHandler
from unittest.mock import patch
from pathlib import Path
root=Path(__file__).resolve().parents[1]
os.environ['VF_DATA']=str(root/'qa'/'unit')
os.environ['VF_PORT']='17822'
for k in ('VF_LLM_URL','VF_LLM_KEY','VF_LLM_MODEL'):os.environ.pop(k,None)
import app,media,products
from openpyxl import Workbook
from PIL import Image
base='http://127.0.0.1:17822'
class LocalEndpoint(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_POST(self):
        self.server.body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.auth=self.headers.get('Authorization')
        self.send_response(200 if self.server.mode!='down' else 503)
        self.end_headers()
        self.wfile.write(json.dumps({'choices':[{'message':{'content':self.server.mode}}]}).encode())

class TestFlow(unittest.TestCase):
    def setUp(self):
        app.DB=media.DATA/(products.uid()+'.db');app.init()
        self.cli=app.app.test_client()
    def call(self,path,fields=None,form=None):
        args={'base_url':base,'headers':{'X-VideoFlow':'1'}}
        if fields is None and form is None:return self.cli.get('/api/'+path,**args)
        return self.cli.post('/api/'+path,json=fields,data=form,**args)
    def state(self):return self.call('state').json
    def test_seed_scope(self):
        sample=self.state()['demo'][0]
        self.assertEqual(len(self.state()['demo']),10)
        x=self.call('save',dict(sample,name='中文商品')).json['item']
        self.assertEqual(self.call('save',sample).status_code,400)
        self.assertEqual(self.call('examples',{}).json['added'],0)
        self.assertEqual(self.state()['demo'][0]['name'],'中文商品')
        self.call('delete',x)
        self.assertEqual(self.call('examples',{}).json['added'],1)
        self.assertEqual(len(self.state()['demo']),10)
    def test_csv_mixed(self):
        text='sku,name,price,lang,style\nVF01,柚子水,¥ 15,zh,film\nvf01,重复,22,zh,beat\n,缺号,,,\nx2,碎瓷,ABC,,\nx3,测试,39,xx,film\nx4,空白,100,zh,bbb'
        res=self.call('import',form={'sheet':(io.BytesIO(text.encode('utf-8-sig')),'test.csv')}).json
        self.assertEqual((res['added'],res['missing'],len(res['issues'])),(1,1,5))
        mine=self.state()['mine'][0]
        self.assertEqual(mine['source'],'离线模板')
        self.assertNotEqual(mine['name'],self.state()['demo'][0]['name'])
        self.assertEqual(self.call('import',form={'sheet':(io.BytesIO(text.encode('gb18030')),'test.csv')}).json['added'],0)
    def test_xlsx_and_matching(self):
        f=io.BytesIO((products.SAMPLES/'catalog.xlsx').read_bytes())
        pic=io.BytesIO((products.SAMPLES/'VF01.jpg').read_bytes())
        res=self.call('import',form={'sheet':(f,'货品.xlsx'),'images':[(pic,'VF01.jpg'),(io.BytesIO(b'bad'),'VF02.jpg')]}).json
        self.assertEqual((res['added'],res['matched'],res['missing']),(10,1,9))
        self.assertTrue(res['issues'])
        self.assertTrue(self.state()['mine'][0]['image'])
        self.assertEqual(self.state()['mine'][2]['copy'],self.state()['demo'][2]['copy'])
    def test_bad_workbook_and_dupe_headers(self):
        for content,name in [(b'xxx','a.xlsx'),(b'name,sku,sku\na,b,c','b.csv'),(b'1','a.pdf'),(b'sku,name\n','blank.csv')]:
            self.assertEqual(self.call('import',form={'sheet':(io.BytesIO(content),name)}).status_code,400)
    def test_queue_restart_snapshot(self):
        p=self.state()['demo'][0]
        self.call('export',dict(ids=[p['id']]))
        self.call('save',dict(p,name='新标题'))
        with app.db(True) as c:c.execute("UPDATE jobs SET state='running'")
        app.init()
        j=self.state()['jobs'][0]
        self.assertEqual(j['state'],'queued')
        self.assertEqual(j['name'],p['name'])
    def test_isolation_retry(self):
        rows=self.state()['demo'][:2]
        self.call('export',dict(ids=[p['id'] for p in rows]))
        with patch('app.encode',side_effect=[ValueError('缺图'),'ok.mp4']):app.do_one();app.do_one()
        done,failed=self.state()['jobs']
        self.assertEqual((failed['state'],done['state']),('failed','done'))
        self.call('save',dict(rows[0],price='$ 1.99'))
        self.call('retry',failed)
        self.assertEqual(self.state()['jobs'][1]['rev'],2)
        self.assertEqual(self.call('retry',failed).status_code,400)
    def test_security(self):
        self.assertEqual(self.cli.post('/api/examples',base_url=base).status_code,403)
        self.assertEqual(self.cli.post('/api/examples',base_url=base,headers={'Origin':'https://outside.invalid','X-VideoFlow':'1'}).status_code,403)
        self.assertEqual(self.cli.get('/api/state',base_url='http://outside.invalid').status_code,403)
        sample=self.state()['demo'][0]
        for updates in [{'sku':'../abc'},{'image':'../state.json'},{'image':'C:/Windows/system.ini'},{'volume':150},{'detail':'../../etc/hosts'}]:
            self.assertEqual(self.call('save',dict(sample,**updates)).status_code,400)
        self.assertEqual(self.call('image',form={'image':(io.BytesIO(b'<svg/>'),'foo.jpg')}).status_code,400)
    def test_long_copy(self):
        p=self.state()['demo'][0]
        for text,lang,price in [('这是很长的口播，'*34,'zh','￥ 1,965.00'),('The amber bottle lasts all evening. '*10,'en','£ 2,310.34')]:
            response=self.call('save',dict(p,lang=lang,copy=text,price=price))
            self.assertEqual(response.status_code,200)
            p=response.json['item']
            self.assertGreater(len(media.phrases(text,lang)),3)
        self.assertEqual(self.call('save',dict(p,copy='a'*481)).status_code,400)
    def test_local_llm(self):
        srv=HTTPServer(('127.0.0.1',0),LocalEndpoint);threading.Thread(target=srv.serve_forever,daemon=True).start()
        try:
            row=self.state()['demo'][0]
            self.assertEqual(self.call('copy',dict(item=row,ai=True)).status_code,400)
            with patch.dict(os.environ,{'VF_LLM_URL':f'http://127.0.0.1:{srv.server_port}/v1','VF_LLM_KEY':'fake-test-token','VF_LLM_MODEL':'contract-test'}):
                srv.mode='清新的柑橘气息。'
                r=self.call('copy',dict(item=row,ai=True))
                self.assertEqual(r.json['text'],srv.mode)
                self.assertEqual(srv.auth,'Bearer fake-test-token')
                self.assertEqual(srv.body['model'],'contract-test')
                self.assertEqual(set(json.loads(srv.body['messages'][1]['content'])),{'name','feature','price','brand'})
                for value in ('','down','错误 fake-test-token'):
                    srv.mode=value;r=self.call('copy',dict(item=row,ai=True))
                    self.assertEqual(r.status_code,400)
                    self.assertNotIn('fake-test-token',r.text)
                self.assertNotIn('fake-test-token',self.call('state').text)
        finally:srv.shutdown();srv.server_close()
if __name__=='__main__':unittest.main(verbosity=2)
