import json,os,sys,httpx
slug=sys.argv[1]
cfg=json.loads(os.environ['BOTS_JSON'])[slug]
url=os.environ['PUBLIC_URL'].rstrip('/')+'/telegram/'+slug
r=httpx.post('https://api.telegram.org/bot'+cfg['token']+'/setWebhook',json={'url':url,'secret_token':cfg['secret'],'allowed_updates':['message']},timeout=20)
if not r.is_success or not r.json().get('ok'): raise SystemExit('Webhook sozlanmadi')
print('Webhook sozlandi')
