import os,re,secrets,hashlib,hmac,json,csv,io,time
from datetime import datetime,date,timezone
from contextlib import asynccontextmanager
from collections import defaultdict,deque
from pathlib import Path
from fastapi import FastAPI,Request,HTTPException,Form
from fastapi.responses import HTMLResponse,RedirectResponse,StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy import create_engine,String,Integer,BigInteger,Boolean,ForeignKey,UniqueConstraint,select,func,Text,Date,event
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from sqlalchemy.exc import IntegrityError
from .regions import REGIONS,CATEGORIES,FORMATS
PROD=os.getenv('APP_ENV')=='production'
SECRET=os.getenv('SESSION_SECRET','local-only-'+secrets.token_hex(32))
DB=os.getenv('DATABASE_URL','sqlite:///./creator_ads.db')
if DB.startswith('postgres://'): DB=DB.replace('postgres://','postgresql+psycopg://',1)
elif DB.startswith('postgresql://'): DB=DB.replace('postgresql://','postgresql+psycopg://',1)
if PROD and (not os.getenv('SESSION_SECRET') or len(SECRET)<32 or DB.startswith('sqlite') or len(os.getenv('SUPERADMIN_PASSWORD',''))<14):
    raise RuntimeError('Production: PostgreSQL, SESSION_SECRET (32+) va SUPERADMIN_PASSWORD (14+) kerak')
engine=create_engine(DB,pool_pre_ping=True,**({'connect_args':{'check_same_thread':False}} if DB.startswith('sqlite') else {}))
if DB.startswith('sqlite'):
    @event.listens_for(engine,'connect')
    def foreign_keys(conn,record): conn.execute('PRAGMA foreign_keys=ON')
class Base(DeclarativeBase): pass
class Tenant(Base):
    __tablename__='tenants'
    id:Mapped[int]=mapped_column(primary_key=True)
    slug:Mapped[str]=mapped_column(String(50),unique=True)
    name:Mapped[str]=mapped_column(String(100))
    active:Mapped[bool]=mapped_column(Boolean,default=True)
class User(Base):
    __tablename__='users'
    id:Mapped[int]=mapped_column(primary_key=True)
    tenant_id:Mapped[int|None]=mapped_column(ForeignKey('tenants.id'),nullable=True)
    username:Mapped[str]=mapped_column(String(80),unique=True)
    password:Mapped[str]=mapped_column(String(200))
    role:Mapped[str]=mapped_column(String(20))
class Client(Base):
    __tablename__='clients'
    __table_args__=(UniqueConstraint('tenant_id','telegram_id'),)
    id:Mapped[int]=mapped_column(primary_key=True)
    tenant_id:Mapped[int]=mapped_column(ForeignKey('tenants.id'),index=True)
    telegram_id:Mapped[int]=mapped_column(BigInteger)
    name:Mapped[str]=mapped_column(String(100))
    phone:Mapped[str]=mapped_column(String(30))
    consent_at:Mapped[str]=mapped_column(String(40))
class Order(Base):
    __tablename__='orders'
    id:Mapped[int]=mapped_column(primary_key=True)
    tenant_id:Mapped[int]=mapped_column(ForeignKey('tenants.id'),index=True)
    client_id:Mapped[int]=mapped_column(ForeignKey('clients.id'))
    region:Mapped[str]=mapped_column(String(80))
    district:Mapped[str]=mapped_column(String(80))
    category:Mapped[str]=mapped_column(String(80))
    business:Mapped[str]=mapped_column(String(120))
    format:Mapped[str]=mapped_column(String(80))
    budget:Mapped[int]=mapped_column(BigInteger,default=0)
    price:Mapped[int]=mapped_column(BigInteger,default=0)
    scheduled:Mapped[date|None]=mapped_column(Date,nullable=True)
    status:Mapped[str]=mapped_column(String(25),default='new')
    created:Mapped[str]=mapped_column(String(40))
class Payment(Base):
    __tablename__='payments'
    id:Mapped[int]=mapped_column(primary_key=True)
    tenant_id:Mapped[int]=mapped_column(ForeignKey('tenants.id'),index=True)
    order_id:Mapped[int]=mapped_column(ForeignKey('orders.id'))
    amount:Mapped[int]=mapped_column(BigInteger)
    method:Mapped[str]=mapped_column(String(30))
    created:Mapped[str]=mapped_column(String(40))
class Draft(Base):
    __tablename__='drafts'
    __table_args__=(UniqueConstraint('tenant_id','telegram_id'),)
    id:Mapped[int]=mapped_column(primary_key=True)
    tenant_id:Mapped[int]=mapped_column(ForeignKey('tenants.id'))
    telegram_id:Mapped[int]=mapped_column(BigInteger)
    step:Mapped[str]=mapped_column(String(30))
    data:Mapped[str]=mapped_column(Text,default='{}')
    updated:Mapped[str]=mapped_column(String(40))
class Seen(Base):
    __tablename__='seen_updates'
    __table_args__=(UniqueConstraint('tenant_id','update_id'),)
    id:Mapped[int]=mapped_column(primary_key=True)
    tenant_id:Mapped[int]=mapped_column(ForeignKey('tenants.id'))
    update_id:Mapped[int]=mapped_column(BigInteger)
class Audit(Base):
    __tablename__='audit'
    id:Mapped[int]=mapped_column(primary_key=True)
    tenant_id:Mapped[int|None]=mapped_column(Integer,nullable=True)
    actor:Mapped[str]=mapped_column(String(80))
    action:Mapped[str]=mapped_column(String(150))
    created:Mapped[str]=mapped_column(String(40))
def now(): return datetime.now(timezone.utc).isoformat()
def hash_pw(p):
    salt=secrets.token_hex(16); return salt+':'+hashlib.pbkdf2_hmac('sha256',p.encode(),salt.encode(),600000).hex()
def verify(p,h):
    try:
        salt,digest=h.split(':'); return hmac.compare_digest(hashlib.pbkdf2_hmac('sha256',p.encode(),salt.encode(),600000).hex(),digest)
    except ValueError: return False
@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        if not db.scalar(select(User).where(User.role=='super')):
            db.add(User(username=os.getenv('SUPERADMIN_USER','superadmin'),password=hash_pw(os.getenv('SUPERADMIN_PASSWORD','LocalDemo-2026!')),role='super'))
        if not PROD and not db.scalar(select(Tenant).where(Tenant.slug=='demo')):
            t=Tenant(slug='demo',name='CREATOR ADS • Demo'); db.add(t); db.flush()
            db.add(User(tenant_id=t.id,username='demo-admin',password=hash_pw('LocalDemo-2026!'),role='admin'))
        db.commit()
    yield
app=FastAPI(title='CREATOR ADS PRO',lifespan=lifespan,docs_url=None if PROD else '/docs',redoc_url=None)
app.add_middleware(SessionMiddleware,secret_key=SECRET,https_only=PROD,same_site='lax',max_age=28800)
ROOT=Path(__file__).parent
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
templates=Jinja2Templates(directory=ROOT/'templates')
@app.middleware('http')
async def headers(req,call):
    res=await call(req)
    res.headers['X-Content-Type-Options']='nosniff'; res.headers['X-Frame-Options']='DENY'; res.headers['Referrer-Policy']='no-referrer'
    res.headers['Content-Security-Policy']="default-src 'self'; style-src 'self'; img-src 'self' data:; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
    if not req.url.path.startswith('/static'): res.headers['Cache-Control']='no-store'
    return res
def csrf(req):
    if 'csrf' not in req.session: req.session['csrf']=secrets.token_urlsafe(32)
    return req.session['csrf']
def check_csrf(req,token):
    if not token or not hmac.compare_digest(req.session.get('csrf',''),token): raise HTTPException(403,'CSRF tekshiruvi')
def auth(req,db,roles):
    u=db.get(User,req.session.get('uid',-1))
    if not u or u.role not in roles: raise HTTPException(403,'Ruxsat yo‘q')
    if u.tenant_id:
        t=db.get(Tenant,u.tenant_id)
        if not t or not t.active: raise HTTPException(403,'Kabinet faol emas')
    return u
def audit(db,u,action): db.add(Audit(tenant_id=u.tenant_id,actor=u.username,action=action,created=now()))
def render(req,name,**data): return templates.TemplateResponse(request=req,name=name,context={'csrf':csrf(req),**data})
def go(url): return RedirectResponse(url,303)
def money(n): return f'{n:,}'.replace(',',' ')
templates.env.filters['money']=money
attempts=defaultdict(deque)
@app.get('/health')
def health():
    with Session(engine) as db: db.execute(select(1)); return {'status':'ok'}
@app.get('/',response_class=HTMLResponse)
def home(req:Request): return render(req,'home.html')
@app.get('/login',response_class=HTMLResponse)
def login(req:Request): return render(req,'login.html',error=None)
@app.post('/login')
def login_post(req:Request,username:str=Form(...),password:str=Form(...),token:str=Form(...)):
    check_csrf(req,token)
    key=req.client.host if req.client else 'unknown'; q=attempts[key]; stamp=time.monotonic()
    while q and stamp-q[0]>300: q.popleft()
    if len(q)>=10: raise HTTPException(429,'Keyinroq urinib ko‘ring')
    q.append(stamp)
    with Session(engine) as db:
        u=db.scalar(select(User).where(User.username==username[:80]))
        if not u or len(password)>256 or not verify(password,u.password): return render(req,'login.html',error='Login yoki parol xato')
        if u.tenant_id and not db.get(Tenant,u.tenant_id).active: raise HTTPException(403,'Kabinet faol emas')
        req.session.clear(); req.session['uid']=u.id; csrf(req); audit(db,u,'login'); db.commit(); q.clear()
        return go('/super' if u.role=='super' else '/admin')
@app.post('/logout')
def logout(req:Request,token:str=Form(...)):
    check_csrf(req,token); req.session.clear(); return go('/login')
STATUS={'new':'Yangi','quoted':'Narx taklif qilindi','accepted':'Qabul qilindi','scheduled':'Rejalashtirildi','done':'Yakunlandi','rejected':'Rad etildi'}
@app.get('/admin',response_class=HTMLResponse)
def admin(req:Request,view:str='overview',q:str='',status:str='',region:str=''):
    with Session(engine) as db:
        u=auth(req,db,('admin','manager')); t=db.get(Tenant,u.tenant_id)
        orders=db.scalars(select(Order).where(Order.tenant_id==t.id).order_by(Order.id.desc())).all()
        clients={c.id:c for c in db.scalars(select(Client).where(Client.tenant_id==t.id))}
        pays=db.scalars(select(Payment).where(Payment.tenant_id==t.id).order_by(Payment.id.desc())).all(); paid=defaultdict(int)
        for p in pays: paid[p.order_id]+=p.amount
        visible=[o for o in orders if (not status or o.status==status) and (not region or o.region==region) and (not q or q.casefold() in (o.business+' '+clients[o.client_id].name+' '+clients[o.client_id].phone).casefold())]
        staff=db.scalars(select(User).where(User.tenant_id==t.id)).all() if u.role=='admin' else []
        return render(req,'admin.html',u=u,t=t,orders=visible,all_orders=orders,clients=clients,pays=pays,paid=paid,view=view,q=q,status=status,region=region,regions=REGIONS,statuses=STATUS,staff=staff,metrics=[len(orders),sum(o.status=='new' for o in orders),sum(p.amount for p in pays),sum(max(0,o.price-paid[o.id]) for o in orders if o.status in ('accepted','scheduled','done'))])
def order_for(db,u,oid):
    o=db.scalar(select(Order).where(Order.id==oid,Order.tenant_id==u.tenant_id).with_for_update())
    if not o: raise HTTPException(404,'Ariza topilmadi')
    return o
@app.post('/admin/order/{oid}')
def edit_order(req:Request,oid:int,token:str=Form(...),price:int=Form(...),status:str=Form(...),scheduled:str=Form('')):
    check_csrf(req,token)
    if not 0<=price<=10**12 or status not in STATUS: raise HTTPException(400,'Noto‘g‘ri qiymat')
    try: day=date.fromisoformat(scheduled) if scheduled else None
    except ValueError: raise HTTPException(400,'Sana xato')
    if status=='scheduled' and not day: raise HTTPException(400,'Sana kerak')
    with Session(engine) as db:
        u=auth(req,db,('admin','manager')); o=order_for(db,u,oid)
        paid=db.scalar(select(func.coalesce(func.sum(Payment.amount),0)).where(Payment.order_id==oid,Payment.tenant_id==u.tenant_id))
        if price<paid: raise HTTPException(400,'Narx to‘langan summadan kichik bo‘lmasin')
        o.price=price; o.status=status; o.scheduled=day; audit(db,u,f'order:{oid}:edit'); db.commit()
    return go('/admin?view=orders')
@app.post('/admin/payment/{oid}')
def payment(req:Request,oid:int,token:str=Form(...),amount:int=Form(...),method:str=Form(...)):
    check_csrf(req,token)
    if amount<=0 or method not in ('Naqd','Bank','Karta'): raise HTTPException(400,'To‘lov xato')
    with Session(engine) as db:
        u=auth(req,db,('admin','manager')); o=order_for(db,u,oid)
        total=db.scalar(select(func.coalesce(func.sum(Payment.amount),0)).where(Payment.order_id==oid,Payment.tenant_id==u.tenant_id))
        if o.status not in ('accepted','scheduled','done') or total+amount>o.price: raise HTTPException(400,'To‘lov tasdiqlangan narxdan oshmasin')
        db.add(Payment(tenant_id=u.tenant_id,order_id=oid,amount=amount,method=method,created=now())); audit(db,u,f'order:{oid}:payment'); db.commit()
    return go('/admin?view=payments')
def validate_user(name,password):
    if not re.fullmatch(r'[A-Za-z0-9_.-]{3,80}',name) or not 14<=len(password)<=128: raise HTTPException(400,'Login 3+ belgidan, parol 14+ belgidan iborat bo‘lsin')
@app.post('/admin/staff')
def staff_add(req:Request,token:str=Form(...),username:str=Form(...),password:str=Form(...)):
    check_csrf(req,token); validate_user(username,password)
    with Session(engine) as db:
        u=auth(req,db,('admin',)); db.add(User(tenant_id=u.tenant_id,username=username,password=hash_pw(password),role='manager')); audit(db,u,'staff:add')
        try: db.commit()
        except IntegrityError: raise HTTPException(409,'Login band')
    return go('/admin?view=staff')
@app.get('/super',response_class=HTMLResponse)
def super_page(req:Request):
    with Session(engine) as db:
        u=auth(req,db,('super',)); return render(req,'super.html',u=u,tenants=db.scalars(select(Tenant).order_by(Tenant.id)).all(),users=db.scalars(select(User).where(User.role=='admin')).all())
@app.post('/super/tenant')
def create_tenant(req:Request,token:str=Form(...),name:str=Form(...),slug:str=Form(...),username:str=Form(...),password:str=Form(...)):
    check_csrf(req,token); validate_user(username,password)
    if not re.fullmatch(r'[a-z0-9-]{3,50}',slug) or not 2<=len(name.strip())<=100: raise HTTPException(400,'Nom yoki slug xato')
    with Session(engine) as db:
        u=auth(req,db,('super',)); t=Tenant(name=name.strip(),slug=slug); db.add(t)
        try:
            db.flush(); db.add(User(tenant_id=t.id,username=username,password=hash_pw(password),role='admin')); audit(db,u,f'tenant:{t.id}:create'); db.commit()
        except IntegrityError: raise HTTPException(409,'Slug yoki login band')
    return go('/super')
@app.post('/super/toggle/{tid}')
def toggle(req:Request,tid:int,token:str=Form(...)):
    check_csrf(req,token)
    with Session(engine) as db:
        u=auth(req,db,('super',)); t=db.get(Tenant,tid)
        if not t: raise HTTPException(404)
        t.active=not t.active; audit(db,u,f'tenant:{tid}:toggle'); db.commit()
    return go('/super')
@app.get('/admin/export')
def export(req:Request):
    with Session(engine) as db:
        u=auth(req,db,('admin',)); buf=io.StringIO(); w=csv.writer(buf); w.writerow(['ID','Biznes','Hudud','Tuman','Tur','Narx','Holat'])
        def safe(s): return "'"+s if s and s[0] in '=+-@\t\r\n' else s
        for o in db.scalars(select(Order).where(Order.tenant_id==u.tenant_id)): w.writerow([o.id,safe(o.business),o.region,safe(o.district),o.format,o.price,STATUS[o.status]])
        audit(db,u,'export'); db.commit()
        return StreamingResponse(iter(['\ufeff'+buf.getvalue()]),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=arizalar.csv'})
from .bot import router
app.include_router(router)
