import os,re
os.environ['APP_ENV']='test'
os.environ['DATABASE_URL']='sqlite://'
from sqlalchemy.pool import StaticPool
from sqlalchemy import create_engine
from fastapi.testclient import TestClient
from app import main,bot
engine=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
main.engine=bot.engine=engine
def test_app():
    with TestClient(main.app) as c:
        assert c.get('/health').status_code==200
        assert 'MUSTAQIL DEMO' in c.get('/portfolio/bobur-mansurov-demo').text
        assert c.get('/admin').status_code==403
        assert c.post('/login',data={'username':'superadmin','password':'LocalDemo-2026!','token':'x'}).status_code==403
        csrf=re.search(r'name="token" value="([^"]+)"',c.get('/login').text).group(1)
        r=c.post('/login',data={'username':'superadmin','password':'LocalDemo-2026!','token':csrf})
        assert r.status_code==200 and 'Super Admin' in r.text
        assert c.post('/telegram/demo',json={}).status_code==403
