import os,json,hmac,re
import httpx
from fastapi import APIRouter,Request,HTTPException,Form
from sqlalchemy import select,func,String,BigInteger,ForeignKey,UniqueConstraint
from sqlalchemy.orm import Session,Mapped,mapped_column
from sqlalchemy.exc import IntegrityError
from .main import Base,engine,Tenant,Client,Order,Draft,Seen,Payment,now,STATUS,money,render,auth,check_csrf,audit,go
from .regions import REGIONS,CATEGORIES,FORMATS
router=APIRouter()
class Tariff(Base):
    __tablename__='tariffs'
    __table_args__=(UniqueConstraint('tenant_id','format'),)
    id:Mapped[int]=mapped_column(primary_key=True)
    tenant_id:Mapped[int]=mapped_column(ForeignKey('tenants.id'),index=True)
    format:Mapped[str]=mapped_column(String(80))
    amount:Mapped[int]=mapped_column(BigInteger,default=0)
@router.get('/portfolio/bobur-mansurov-demo')
def portfolio(req:Request):
    return render(req,'portfolio.html')
@router.get('/admin/tariffs')
def tariffs(req:Request):
    with Session(engine) as db:
        u=auth(req,db,('admin','manager'))
        prices={p.format:p.amount for p in db.scalars(select(Tariff).where(Tariff.tenant_id==u.tenant_id))}
        return render(req,'tariffs.html',formats=FORMATS,prices=prices,u=u)
@router.post('/admin/tariffs')
def tariff_save(req:Request,token:str=Form(...),format:str=Form(...),amount:int=Form(...)):
    check_csrf(req,token)
    if format not in FORMATS or not 0<=amount<=10**12: raise HTTPException(400,'Tarif xato')
    with Session(engine) as db:
        u=auth(req,db,('admin',))
        p=db.scalar(select(Tariff).where(Tariff.tenant_id==u.tenant_id,Tariff.format==format))
        if p: p.amount=amount
        else: db.add(Tariff(tenant_id=u.tenant_id,format=format,amount=amount))
        audit(db,u,'tariff:edit'); db.commit()
    return go('/admin/tariffs')
MENU=['📢 Reklama buyurtma qilish','📋 Arizalarim','🔒 Maxfiylik','❌ Bekor qilish','💳 Reklama narxlari','🎬 Portfolio']
def keyboard(values):
    return {'keyboard':[[{'text':v} for v in values[i:i+2]] for i in range(0,len(values),2)],'resize_keyboard':True,'one_time_keyboard':True}
def reply(text,keys=None,contact=False):
    return {'text':text,'reply_markup':({'keyboard':[[{'text':'📱 Telefonni ulashish','request_contact':True}],[{'text':'❌ Bekor qilish'}]],'resize_keyboard':True,'one_time_keyboard':True} if contact else keyboard(keys) if keys else {'remove_keyboard':True})}
def config(slug):
    return json.loads(os.getenv('BOTS_JSON','{}')).get(slug,{})
def process(db,t,msg):
    uid=msg['from']['id']; txt=(msg.get('text') or '').strip(); d=db.scalar(select(Draft).where(Draft.tenant_id==t.id,Draft.telegram_id==uid)); data=json.loads(d.data) if d else {}
    def step(s,data):
        nonlocal d
        if not d: d=Draft(tenant_id=t.id,telegram_id=uid,step=s,data='{}',updated=now()); db.add(d)
        d.step=s; d.data=json.dumps(data,ensure_ascii=False); d.updated=now()
    def clear():
        if d: db.delete(d)
    if txt in ('/start','/cancel',MENU[3]):
        clear(); return reply(f'{t.name}\n'+('Mustaqil demo — rasmiy hamkorlik emas.' if t.slug=='bobur-mansurov-demo' else 'Reklama va hamkorlik markaziga xush kelibsiz!'),MENU),None
    if txt in ('/privacy',MENU[2]):
        return reply('Ma’lumotlar reklama arizasiga javob berish uchun saqlanadi. Telefon faqat vakolatli menejerga ko‘rinadi. Rozilik ixtiyoriy. /cancel — qoralamani bekor qilish. /delete — kontaktlarni shaxssizlantirish. Faqat voyaga yetgan biznes vakillari uchun.',MENU),None
    if txt=='/delete':
        clear(); c=db.scalar(select(Client).where(Client.tenant_id==t.id,Client.telegram_id==uid))
        if c: c.name='Anonim mijoz'; c.phone=''; c.telegram_id=-c.id
        return reply('Kontakt ma’lumotlari o‘chirildi, moliyaviy yozuvlar shaxssizlantirildi.',MENU),None
    if txt==MENU[1]:
        clear(); c=db.scalar(select(Client).where(Client.tenant_id==t.id,Client.telegram_id==uid)); orders=db.scalars(select(Order).where(Order.tenant_id==t.id,Order.client_id==c.id).order_by(Order.id.desc()).limit(10)).all() if c else []
        lines=[]
        for o in orders:
            paid=db.scalar(select(func.coalesce(func.sum(Payment.amount),0)).where(Payment.tenant_id==t.id,Payment.order_id==o.id))
            lines.append(f'#{o.id} · {o.business}\n{STATUS[o.status]} · Narx: {money(o.price)} so‘m · To‘langan: {money(paid)} · Sana: {o.scheduled or "belgilanmagan"}')
        return reply('\n\n'.join(lines) or 'Hozircha arizalar yo‘q.',MENU),None
    if txt==MENU[4]:
        clear()
        prices={p.format:p.amount for p in db.scalars(select(Tariff).where(Tariff.tenant_id==t.id))}
        lines=[f"{f}: {money(prices[f])} so‘m" if prices.get(f) else f"{f}: kelishiladi" for f in FORMATS]
        if t.slug=='bobur-mansurov-demo': return reply('DEMO — tasdiqlangan haqiqiy tariflar yo‘q.\n'+'\n'.join(f+': individual kelishuv' for f in FORMATS),MENU),None
        return reply('REKLAMA TARIFLARI\n'+'\n'.join(lines)+'\nYakuniy narx individual ariza asosida tasdiqlanadi.',MENU),None
    if txt==MENU[5]:
        clear()
        if t.slug=='bobur-mansurov-demo':
            payload=reply('Bobur Mansurov uchun media-kit konsepti. Mustaqil demo, rasmiy hamkorlik emas. Instagram: @boburmansurov_',MENU)
            url=os.getenv('PUBLIC_URL','').rstrip('/')
            if url.startswith('https://'): payload['text']+='\n'+url+'/portfolio/bobur-mansurov-demo'
            return payload,None
        return reply('Portfolio: Reels, Stories, Post va individual reklama loyihalari. Tasdiqlangan ish namunalarini menejerdan so‘rashingiz mumkin.',MENU),None
    if txt==MENU[0]:
        if t.slug=='bobur-mansurov-demo': return reply('Bu mustaqil konsept. Haqiqiy reklama arizalari va kontaktlar qabul qilinmaydi.',MENU),None
        step('consent',{}); return reply('Faqat 18 yoshdan katta biznes vakillari uchun. Ism, telefon va biznes ma’lumotlaringiz reklama so‘rovini ko‘rib chiqish uchun menejerga taqdim etiladi. Rozimisiz?', ['✅ 18+ va roziman','❌ Bekor qilish']),None
    if not d: return reply('Menyudan xizmatni tanlang.',MENU),None
    s=d.step
    if s=='consent':
        if txt!='✅ 18+ va roziman': return reply('Davom etish uchun rozilik kerak.', ['✅ 18+ va roziman','❌ Bekor qilish']),None
        data['consent_at']=now(); step('name',data); return reply('Ism va familiyangizni kiriting.'),None
    if s=='name':
        if not 2<=len(txt)<=100: return reply('Ismni 2–100 belgida kiriting.'),None
        data['name']=txt; step('phone',data); return reply('O‘z telefon raqamingizni ulashing.',contact=True),None
    if s=='phone':
        c=msg.get('contact',{}); phone=c.get('phone_number','')
        if c.get('user_id')!=uid or not re.fullmatch(r'\+?\d{7,15}',phone): return reply('Faqat o‘zingizning kontaktingizni ulashing.',contact=True),None
        data['phone']=phone; step('region',data); return reply('Viloyatni tanlang.',list(REGIONS)),None
    if s=='region':
        if txt not in REGIONS: return reply('Hududni tanlang.',list(REGIONS)),None
        data['region']=txt; step('district',data); return reply('Tuman yoki shaharni tanlang.',REGIONS[txt]+['Boshqa hudud']),None
    if s=='district':
        if txt not in REGIONS[data['region']]+['Boshqa hudud']: return reply('Ro‘yxatdan tanlang.',REGIONS[data['region']]+['Boshqa hudud']),None
        if txt=='Boshqa hudud': step('district_text',data); return reply('Tuman / shahar nomini kiriting.'),None
    if s in ('district','district_text'):
        if not 2<=len(txt)<=80: return reply('Hudud nomini kiriting.'),None
        data['district']=txt; step('category',data); return reply('Biznes yo‘nalishini tanlang.',CATEGORIES),None
    if s=='category':
        if txt not in CATEGORIES: return reply('Yo‘nalishni tanlang.',CATEGORIES),None
        data['category']=txt; step('business',data); return reply('Do‘kon yoki korxona nomini kiriting.'),None
    if s=='business':
        if not 2<=len(txt)<=120: return reply('Biznes nomini kiriting.'),None
        data['business']=txt; step('format',data); return reply('Reklama turini tanlang.',FORMATS),None
    if s=='format':
        if txt not in FORMATS: return reply('Turni tanlang.',FORMATS),None
        data['format']=txt; step('budget',data); return reply('Budjetni so‘mda raqam bilan yozing yoki 0 (kelishiladi).'),None
    if s=='budget':
        try: n=int(txt.replace(' ','')); assert 0<=n<=10**12
        except (ValueError,AssertionError): return reply('0 dan 1 trilliongacha raqam kiriting.'),None
        data['budget']=n; step('confirm',data); return reply(f"Arizani tekshiring:\n{data['name']} · {data['phone']}\n{data['region']} / {data['district']}\n{data['business']} · {data['category']}\n{data['format']} · {money(n)} so‘m",['✅ Yuborish','❌ Bekor qilish']),None
    if s=='confirm':
        if txt!='✅ Yuborish': return reply('Tasdiqlang yoki bekor qiling.',['✅ Yuborish','❌ Bekor qilish']),None
        c=db.scalar(select(Client).where(Client.tenant_id==t.id,Client.telegram_id==uid))
        if not c: c=Client(tenant_id=t.id,telegram_id=uid,name=data['name'],phone=data['phone'],consent_at=data['consent_at']); db.add(c); db.flush()
        else: c.name=data['name']; c.phone=data['phone']; c.consent_at=data['consent_at']
        o=Order(tenant_id=t.id,client_id=c.id,created=now(),**{k:data[k] for k in ('region','district','category','business','format','budget')}); db.add(o); db.flush(); clear()
        return reply(f'✅ Ariza #{o.id} qabul qilindi. Menejer bog‘lanadi. Holatini Arizalarim bo‘limida ko‘ring.',MENU),o.id
    clear(); return reply('Qaytadan boshlang.',MENU),None
async def send(token,chat,payload):
    async with httpx.AsyncClient(timeout=12) as client:
        r=await client.post(f'https://api.telegram.org/bot{token}/sendMessage',json={'chat_id':chat,**payload}); r.raise_for_status()
@router.post('/telegram/{slug}')
async def webhook(slug:str,request:Request):
    cfg=config(slug); expected=cfg.get('secret',''); supplied=request.headers.get('X-Telegram-Bot-Api-Secret-Token','')
    if not expected or not hmac.compare_digest(expected,supplied) or not cfg.get('token'): raise HTTPException(403)
    if int(request.headers.get('content-length','0'))>65536: raise HTTPException(413)
    raw=await request.body()
    if len(raw)>65536: raise HTTPException(413)
    update=json.loads(raw); msg=update.get('message',{}); uid=msg.get('from',{}).get('id')
    if not isinstance(uid,int) or msg.get('chat',{}).get('type')!='private' or msg['chat']['id']!=uid or msg['from'].get('is_bot') or not isinstance(update.get('update_id'),int): return {'ok':True}
    with Session(engine) as db:
        t=db.scalar(select(Tenant).where(Tenant.slug==slug,Tenant.active==True).with_for_update())
        if not t: raise HTTPException(404)
        db.add(Seen(tenant_id=t.id,update_id=update['update_id']))
        try: db.flush()
        except IntegrityError: db.rollback(); return {'ok':True,'duplicate':True}
        payload,oid=process(db,t,msg); db.commit()
    try:
        await send(cfg['token'],uid,payload)
        if oid and cfg.get('manager_chat_id'): await send(cfg['token'],cfg['manager_chat_id'],reply(f'🔔 Yangi reklama arizasi #{oid}. Tafsilotlar himoyalangan admin kabinetida.'))
    except httpx.HTTPError: return {'ok':True,'delivery':'failed'}
    return {'ok':True}
