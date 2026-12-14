"""ANEIRA paid memberships, institution allocation and private PHOENIX access.

Uses the existing encrypted durable SQLite account store. Only billing metadata and
opaque redemption-code hashes enter membership tables; survivor records remain in
storage.records encrypted and inaccessible to institution managers.
"""
import os, time, secrets, hashlib, hmac, json, re
from urllib.parse import urlencode
import httpx
import storage

PLANS = {
 'individual_monthly': {'name':'Individual Monthly','cents':700,'interval':'month','seats':1,'kind':'individual'},
 'individual_yearly': {'name':'Individual Annual','cents':6400,'interval':'year','seats':1,'kind':'individual'},
 'org_10_yearly': {'name':'Community','cents':44900,'interval':'year','seats':10,'kind':'organization'},
 'org_25_yearly': {'name':'Organization','cents':99900,'interval':'year','seats':25,'kind':'organization'},
 'org_50_yearly': {'name':'Institutional','cents':179900,'interval':'year','seats':50,'kind':'organization'},
 'org_100_yearly': {'name':'Enterprise','cents':299900,'interval':'year','seats':100,'kind':'organization'},
}
ACTIVE={'active'}

def init():
 with storage.connect() as db:
  db.executescript('''
  CREATE TABLE IF NOT EXISTS aneira_subscriptions(
    provider_subscription_id TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider_customer_id TEXT, plan_code TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'incomplete',
    period_end INTEGER, updated REAL NOT NULL, event_created INTEGER NOT NULL DEFAULT 0);
  CREATE INDEX IF NOT EXISTS idx_sub_owner ON aneira_subscriptions(user_id);
  CREATE TABLE IF NOT EXISTS aneira_organizations(
    id INTEGER PRIMARY KEY AUTOINCREMENT, subscription_id TEXT NOT NULL UNIQUE REFERENCES aneira_subscriptions(provider_subscription_id) ON DELETE CASCADE,
    owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    organization_name TEXT NOT NULL, seat_limit INTEGER NOT NULL, created REAL NOT NULL);
  CREATE TABLE IF NOT EXISTS aneira_codes(
    code_hash TEXT PRIMARY KEY, prefix TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('phoenix','organization')),
    organization_id INTEGER REFERENCES aneira_organizations(id) ON DELETE CASCADE,
    issuer_uid INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created REAL NOT NULL, expires REAL, redeemed_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    redeemed_at REAL, revoked INTEGER NOT NULL DEFAULT 0);
  CREATE INDEX IF NOT EXISTS idx_code_organization ON aneira_codes(organization_id);
   CREATE TABLE IF NOT EXISTS aneira_phoenix_notes(code_hash TEXT PRIMARY KEY REFERENCES aneira_codes(code_hash) ON DELETE CASCADE, recipient TEXT NOT NULL DEFAULT '', purpose TEXT NOT NULL DEFAULT '', organization TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '', updated REAL NOT NULL);
  CREATE TABLE IF NOT EXISTS aneira_free_trials(user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,started REAL NOT NULL,expires REAL NOT NULL);
  CREATE TABLE IF NOT EXISTS aneira_trial_issuance(email_hash TEXT PRIMARY KEY, user_id INTEGER, code_hash TEXT NOT NULL UNIQUE, code_prefix TEXT NOT NULL, created REAL NOT NULL, expires REAL NOT NULL);
  CREATE TABLE IF NOT EXISTS aneira_corporate_inquiries(id INTEGER PRIMARY KEY AUTOINCREMENT,organization TEXT NOT NULL,contact_name TEXT NOT NULL,email TEXT NOT NULL,phone TEXT,message TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'new',created REAL NOT NULL,updated REAL NOT NULL);
  CREATE INDEX IF NOT EXISTS idx_aneira_inquiries_created ON aneira_corporate_inquiries(created);
  CREATE TABLE IF NOT EXISTS aneira_webhook_events(event_id TEXT PRIMARY KEY,received REAL NOT NULL);
  CREATE TABLE IF NOT EXISTS aneira_redemption_attempts(user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    attempted REAL NOT NULL, succeeded INTEGER NOT NULL DEFAULT 0);
  CREATE INDEX IF NOT EXISTS idx_redeem_attempts ON aneira_redemption_attempts(user_id,attempted);
  ''')
  cols={x['name'] for x in db.execute('PRAGMA table_info(aneira_subscriptions)')}
  if 'event_created' not in cols:db.execute('ALTER TABLE aneira_subscriptions ADD COLUMN event_created INTEGER NOT NULL DEFAULT 0')

def plan_public():
 return [{'code':k,'name':v['name'],'price_usd':v['cents']/100,'interval':v['interval'],'seats':v['seats'],'kind':v['kind']} for k,v in PLANS.items() if v['kind']=='individual']

def _active_subscription(user_id):
 with storage.connect() as db:
  return db.execute("SELECT plan_code,status FROM aneira_subscriptions WHERE user_id=? AND plan_code LIKE 'individual_%' AND status IN ('active','trialing') AND (period_end IS NULL OR period_end>?) LIMIT 1",(user_id,time.time())).fetchone()

def trial_status(user_id):
 with storage.connect() as db:
  row=db.execute('SELECT started,expires FROM aneira_free_trials WHERE user_id=?',(user_id,)).fetchone()
 return {'used':bool(row),'active':bool(row and row['expires']>time.time()),'expires_at':row['expires'] if row else None}

def start_trial(user_id):
 """Issue a one-time, account-bound 24-hour access code and activate it atomically."""
 now=time.time()
 with storage.connect() as db:
  db.execute('BEGIN IMMEDIATE')
  profile=db.execute('SELECT email FROM users WHERE id=?',(user_id,)).fetchone()
  if not profile:raise ValueError('Account not found')
  identity=hashlib.sha256(profile['email'].strip().casefold().encode()).hexdigest()
  if db.execute('SELECT 1 FROM aneira_trial_issuance WHERE email_hash=?',(identity,)).fetchone() or db.execute('SELECT 1 FROM aneira_free_trials WHERE user_id=?',(user_id,)).fetchone():
   raise ValueError('The 24-hour free trial has already been used for this email address')
  if db.execute("SELECT 1 FROM aneira_subscriptions WHERE user_id=? AND status IN ('active','trialing')",(user_id,)).fetchone():raise ValueError('An active membership already exists')
  if db.execute('SELECT 1 FROM aneira_codes WHERE redeemed_by=? AND revoked=0',(user_id,)).fetchone():raise ValueError('This account already has membership access')
  code='ANEIRA-24H-'+secrets.token_hex(8).upper()
  db.execute('INSERT INTO aneira_trial_issuance(email_hash,user_id,code_hash,code_prefix,created,expires) VALUES(?,?,?,?,?,?)',
    (identity,user_id,hashlib.sha256(code.encode()).hexdigest(),code[:13],now,now+86400))
  db.execute('INSERT INTO aneira_free_trials(user_id,started,expires) VALUES(?,?,?)',(user_id,now,now+86400))
 return {'active':True,'used':True,'expires_at':now+86400,'code':code,'access':'free_trial'}

def create_inquiry(organization,contact_name,email,phone,message):
 now=time.time()
 with storage.connect() as db:
  cur=db.execute('INSERT INTO aneira_corporate_inquiries(organization,contact_name,email,phone,message,created,updated) VALUES(?,?,?,?,?,?,?)',(organization,contact_name,email,phone,message,now,now))
  return cur.lastrowid

def list_inquiries(status='',limit=100):
 with storage.connect() as db:
  if status:return [dict(r) for r in db.execute('SELECT * FROM aneira_corporate_inquiries WHERE status=? ORDER BY created DESC LIMIT ?',(status,limit))]
  return [dict(r) for r in db.execute('SELECT * FROM aneira_corporate_inquiries ORDER BY created DESC LIMIT ?',(limit,))]

def update_inquiry(inquiry_id,status):
 if status not in ('new','contacted','in_progress','closed'):raise ValueError('Invalid inquiry status')
 with storage.connect() as db:
  cur=db.execute('UPDATE aneira_corporate_inquiries SET status=?,updated=? WHERE id=?',(status,time.time(),inquiry_id))
 return bool(cur.rowcount)

def inquiry_count():
 with storage.connect() as db:return db.execute("SELECT COUNT(*) FROM aneira_corporate_inquiries WHERE status='new'").fetchone()[0]

def access(user_id):
 if storage.is_admin(user_id):return {'active':True,'source':'platform_administrator'}
 if _active_subscription(user_id):return {'active':True,'source':'individual_subscription'}
 # Paid institutional owners can also enter their own platform and manage seats.
 with storage.connect() as db:
  institution=db.execute("""SELECT o.organization_name FROM aneira_organizations o JOIN aneira_subscriptions s
      ON s.provider_subscription_id=o.subscription_id WHERE o.owner_id=? AND s.status IN ('active','trialing') AND (s.period_end IS NULL OR s.period_end>?) LIMIT 1""",(user_id,time.time())).fetchone()
  if institution:return {'active':True,'source':'organization_owner','organization_name':institution['organization_name']}
 with storage.connect() as db:
  free=db.execute("SELECT 1 FROM aneira_codes WHERE kind='phoenix' AND redeemed_by=? AND revoked=0 AND (expires IS NULL OR expires>?) LIMIT 1",(user_id,time.time())).fetchone()
  if free:return {'active':True,'source':'phoenix'}
  org=db.execute("""SELECT o.id,o.organization_name FROM aneira_codes c JOIN aneira_organizations o ON o.id=c.organization_id
      JOIN aneira_subscriptions s ON s.provider_subscription_id=o.subscription_id
      WHERE c.kind='organization' AND c.redeemed_by=? AND c.revoked=0 AND (c.expires IS NULL OR c.expires>?) AND s.status IN ('active','trialing') AND (s.period_end IS NULL OR s.period_end>?) LIMIT 1""",(user_id,time.time(),time.time())).fetchone()
  if org:return {'active':True,'source':'organization','organization_name':org['organization_name']}
 if trial_status(user_id)['active']:return {'active':True,'source':'free_trial'}
 return {'active':False,'source':None}

def owned_organizations(user_id):
 with storage.connect() as db:
  rows=db.execute("""SELECT o.id,o.organization_name,o.seat_limit,s.status,s.plan_code FROM aneira_organizations o
     JOIN aneira_subscriptions s ON o.subscription_id=s.provider_subscription_id WHERE o.owner_id=? ORDER BY o.id DESC""",(user_id,)).fetchall()
 return [dict(r) for r in rows]

def org_overview(owner_uid,organization_id):
 with storage.connect() as db:
  r=db.execute("""SELECT o.id,o.organization_name,o.seat_limit,o.owner_id,s.status,s.plan_code,
    (SELECT COUNT(*) FROM aneira_codes c WHERE c.organization_id=o.id AND c.revoked=0) issued
    FROM aneira_organizations o JOIN aneira_subscriptions s ON o.subscription_id=s.provider_subscription_id
    WHERE o.id=? AND o.owner_id=?""",(organization_id,owner_uid)).fetchone()
  if not r:return None
  data=dict(r)
  data.pop('owner_id',None)
  data['available']=max(0,data['seat_limit']-data['issued'])
  data['codes']=[dict(x) for x in db.execute("""SELECT code_hash, prefix, created, redeemed_at, revoked,
    CASE WHEN redeemed_by IS NULL THEN 0 ELSE 1 END redeemed FROM aneira_codes WHERE organization_id=? ORDER BY created DESC LIMIT 200""",(organization_id,))]
  return data

def _new_code(kind):
 raw=('PHX' if kind=='phoenix' else 'ANR')+'-'+secrets.token_urlsafe(20)
 return raw,hashlib.sha256(raw.encode()).hexdigest(),raw[:7]+'…'+raw[-4:]

def issue_codes(actor_uid,kind,count,organization_id=None,expires_days=None,recipient='',purpose='',recipient_organization='',notes=''):
 count=int(count)
 if not 1<=count<=100:raise ValueError('Issue between 1 and 100 codes at a time')
 if kind not in ('phoenix','organization'):raise ValueError('Invalid access program')
 if kind=='phoenix' and not storage.is_admin(actor_uid):raise PermissionError('Platform administrator permission required')
 if kind=='organization' and organization_id is None:raise ValueError('Choose an organization')
 expires=time.time()+expires_days*86400 if expires_days is not None else None
 if expires_days is not None and not 1<=expires_days<=3650:raise ValueError('Invalid expiration')
 issued=[]
 with storage.connect() as db:
  db.execute('BEGIN IMMEDIATE')
  if kind=='organization':
   org=db.execute("""SELECT o.seat_limit,s.status,s.period_end,(SELECT COUNT(*) FROM aneira_codes c WHERE c.organization_id=o.id AND c.revoked=0) issued
    FROM aneira_organizations o JOIN aneira_subscriptions s ON o.subscription_id=s.provider_subscription_id
    WHERE o.id=? AND o.owner_id=?""",(organization_id,actor_uid)).fetchone()
   if not org:raise PermissionError('Organization is not managed by this account')
   if org['status'] not in ACTIVE or (org['period_end'] is not None and org['period_end']<=time.time()):raise ValueError('Organization membership must be active before codes can be issued')
   if count>org['seat_limit']-org['issued']:raise ValueError('Not enough unassigned memberships in this organization')
  for _ in range(count):
   code,digest,prefix=_new_code(kind)
   db.execute('INSERT INTO aneira_codes(code_hash,prefix,kind,organization_id,issuer_uid,created,expires) VALUES(?,?,?,?,?,?,?)',
     (digest,prefix,kind,organization_id,actor_uid,time.time(),expires))
   if kind=='phoenix':
    db.execute('INSERT INTO aneira_phoenix_notes(code_hash,recipient,purpose,organization,notes,updated) VALUES(?,?,?,?,?,?)',(digest,recipient[:160],purpose[:200],recipient_organization[:160],notes[:1000],time.time()))
   issued.append(code)
 return issued

def redeem(user_id,code):
 if len(code)>100 or not re.fullmatch(r'(PHX|ANR)-[A-Za-z0-9_-]{20,80}',code):raise ValueError('Invalid or unavailable access code')
 now=time.time();digest=hashlib.sha256(code.encode()).hexdigest()
 with storage.connect() as db:
  db.execute('BEGIN IMMEDIATE')
  attempts=db.execute('SELECT COUNT(*) FROM aneira_redemption_attempts WHERE user_id=? AND attempted>? AND succeeded=0',(user_id,now-900)).fetchone()[0]
  if attempts>=12:raise ValueError('Too many attempts. Please try again later')
  row=db.execute('SELECT * FROM aneira_codes WHERE code_hash=?',(digest,)).fetchone()
  if not row or row['revoked'] or row['redeemed_by'] is not None or (row['expires'] and row['expires']<=now):
   db.execute('INSERT INTO aneira_redemption_attempts(user_id,attempted,succeeded) VALUES(?,?,0)',(user_id,now))
   return None
  if row['kind']=='organization':
   sub=db.execute("""SELECT s.status,s.period_end FROM aneira_organizations o JOIN aneira_subscriptions s ON s.provider_subscription_id=o.subscription_id WHERE o.id=?""",(row['organization_id'],)).fetchone()
   if not sub or sub['status'] not in ACTIVE or (sub['period_end'] is not None and sub['period_end']<=now):
    db.execute('INSERT INTO aneira_redemption_attempts(user_id,attempted,succeeded) VALUES(?,?,0)',(user_id,now))
    return None
   if db.execute("SELECT 1 FROM aneira_codes WHERE kind='organization' AND organization_id=? AND redeemed_by=? AND revoked=0",(row['organization_id'],user_id)).fetchone():
    raise ValueError('Your account already has a membership through this organization')
  db.execute('UPDATE aneira_codes SET redeemed_by=?,redeemed_at=? WHERE code_hash=? AND redeemed_by IS NULL',(user_id,now,digest))
  db.execute('INSERT INTO aneira_redemption_attempts(user_id,attempted,succeeded) VALUES(?,?,1)',(user_id,now))
 return {'granted':True,'program':row['kind']}

def codes_for_platform():
 with storage.connect() as db:
  r=db.execute("""SELECT c.code_hash,c.prefix,c.created,c.redeemed_at,c.revoked,c.expires,
     CASE WHEN c.redeemed_by IS NULL THEN 0 ELSE 1 END redeemed,
      COALESCE(n.recipient,'') recipient,COALESCE(n.purpose,'') purpose,COALESCE(n.organization,'') organization,COALESCE(n.notes,'') notes,
      u.email redeemed_email
     FROM aneira_codes c LEFT JOIN aneira_phoenix_notes n ON n.code_hash=c.code_hash
      LEFT JOIN users u ON u.id=c.redeemed_by
      WHERE c.kind='phoenix' ORDER BY c.created DESC LIMIT 200""").fetchall()
  totals=db.execute("SELECT COUNT(*) total, SUM(CASE WHEN redeemed_by IS NOT NULL AND revoked=0 THEN 1 ELSE 0 END) redeemed FROM aneira_codes WHERE kind='phoenix'").fetchone()
 return {'total_issued':totals['total'],'redeemed':int(totals['redeemed'] or 0),'recent':[dict(x) for x in r]}

def update_phoenix_notes(actor_uid,code_hash,recipient='',purpose='',organization='',notes=''):
 if not storage.is_admin(actor_uid):raise PermissionError('Administrator access required')
 with storage.connect() as db:
  found=db.execute("SELECT 1 FROM aneira_codes WHERE code_hash=? AND kind='phoenix'",(code_hash,)).fetchone()
  if not found:raise ValueError('PHOENIX invitation not found')
  db.execute('INSERT INTO aneira_phoenix_notes(code_hash,recipient,purpose,organization,notes,updated) VALUES(?,?,?,?,?,?) ON CONFLICT(code_hash) DO UPDATE SET recipient=excluded.recipient,purpose=excluded.purpose,organization=excluded.organization,notes=excluded.notes,updated=excluded.updated',(code_hash,recipient[:160],purpose[:200],organization[:160],notes[:1000],time.time()))
 return {'saved':True}

def revoke(actor_uid,code_hash,organization_id=None):
 with storage.connect() as db:
  db.execute('BEGIN IMMEDIATE')
  code=db.execute('SELECT * FROM aneira_codes WHERE code_hash=?',(code_hash,)).fetchone()
  if not code:raise ValueError('Code not found')
  if code['kind']=='phoenix':
   if not storage.is_admin(actor_uid):raise PermissionError('Administrator access required')
  else:
   if code['organization_id']!=organization_id:raise PermissionError('Wrong organization')
   owner=db.execute('SELECT owner_id FROM aneira_organizations WHERE id=?',(organization_id,)).fetchone()
   if not owner or owner['owner_id']!=actor_uid:raise PermissionError('Organization administrator access required')
  db.execute('UPDATE aneira_codes SET revoked=1 WHERE code_hash=?',(code_hash,))
 return {'revoked':True}

def _stripe_key():
 return (os.environ.get('ANEIRA_STRIPE_SECRET_KEY') or os.environ.get('STRIPE_SECRET_KEY') or os.environ.get('STRIPE_API_KEY') or '').strip()

def stripe_available():
 # Checkout needs the Stripe API key. Webhook configuration is independently
 # checked when Stripe sends events, so it must not block checkout creation.
 key=_stripe_key()
 return key.startswith('sk_live_') or key.startswith('rk_live_') or key.startswith('sk_test_') or key.startswith('rk_test_')


def stripe_call(path,fields):
 secret=_stripe_key()
 if not secret:raise RuntimeError('Payments are being configured. Please return later.')
 try:
  response=httpx.post('https://api.stripe.com/v1/'+path,data=fields,auth=(secret,''),timeout=20)
  if response.status_code >= 400:
   try: details=response.json().get('error',{})
   except ValueError: details={}
   message=str(details.get('message') or 'Stripe checkout request failed')
   raise RuntimeError('Payment provider rejected checkout: '+message[:240])
  return response.json()
 except (httpx.HTTPError,ValueError) as exc:
  raise RuntimeError('The secure payment provider could not start the requested session.') from exc

def checkout(user_id,email,plan_code,org_name=None,free_trial=False):
 if plan_code not in ('individual_monthly','individual_yearly'):raise ValueError('Contact for corporate pricing')
 plan=PLANS[plan_code]
 if plan['kind']=='organization':
  org_name=(org_name or '').strip()
  if not 3<=len(org_name)<=100:raise ValueError('Enter your organization name')
 else:org_name=''
 if not stripe_available():raise RuntimeError('Secure subscriptions are being connected; checkout is not active yet')
 if free_trial:
  if plan_code!='individual_monthly':raise ValueError('Free trial is available with the monthly plan')
  if trial_status(user_id)['used']:raise ValueError('This account has already used its free trial')
  with storage.connect() as db:
   if db.execute("SELECT 1 FROM aneira_subscriptions WHERE user_id=? AND status IN ('trialing','active')",(user_id,)).fetchone():raise ValueError('This account already has a subscription')
   if db.execute('SELECT 1 FROM aneira_codes WHERE redeemed_by=?',(user_id,)).fetchone():raise ValueError('This account already has access')
 # Prevent a second independent recurring subscription under this owner.
 with storage.connect() as db:
  existing=db.execute("SELECT 1 FROM aneira_subscriptions WHERE user_id=? AND status IN ('active','trialing') AND (period_end IS NULL OR period_end>?) AND plan_code LIKE ? LIMIT 1",(user_id,time.time(),'org_%' if plan['kind']=='organization' else 'individual_%')).fetchone()
 if existing:raise ValueError('You already have an active membership of this type. Manage it from your billing page.')
 base=os.environ.get('ANEIRA_PUBLIC_URL','https://amiera-qzt4.onrender.com').rstrip('/')
 data={
  'mode':'subscription','client_reference_id':str(user_id),'customer_email':email,
  'success_url':base+'/membership/?status=returned&session_id={CHECKOUT_SESSION_ID}',
  'cancel_url':base+'/membership/?status=cancelled',
  'line_items[0][quantity]':'1',
  'metadata[user_id]':str(user_id),'metadata[plan_code]':plan_code,
  'metadata[organization_name]':org_name,
  'subscription_data[metadata][user_id]':str(user_id),
  'subscription_data[metadata][plan_code]':plan_code,
  'subscription_data[metadata][organization_name]':org_name,
  'billing_address_collection':'auto',
  'allow_promotion_codes':'false',
 }
 if free_trial:
  data.update({'payment_method_collection':'if_required','subscription_data[trial_period_days]':'1','subscription_data[trial_settings][end_behavior][missing_payment_method]':'cancel','subscription_data[metadata][aneira_trial]':'24_hour','metadata[aneira_trial]':'24_hour'})
 recurring_prices={
  'individual_monthly':os.environ.get('ANEIRA_STRIPE_MONTHLY_PRICE_ID','price_1UcGYj2Ei05ZtJegkeN774bM'),
  'individual_yearly':os.environ.get('ANEIRA_STRIPE_ANNUAL_PRICE_ID','price_1UkEFw2Ei05ZtJegAqpdgyhJ'),
 }
 if plan_code in recurring_prices:
  data['line_items[0][price]']=recurring_prices[plan_code]
 else:
  # Existing institutional plans remain separate; their live Stripe catalog
  # entries must be configured before switching them to Managed Payments.
  data.update({
   'line_items[0][price_data][currency]':'usd',
   'line_items[0][price_data][unit_amount]':str(plan['cents']),
   'line_items[0][price_data][recurring][interval]':plan['interval'],
   'line_items[0][price_data][product_data][name]':'ANEIRA — '+plan['name'],
  })
 return stripe_call('checkout/sessions',data)['url']

def stripe_get(path):
 secret=_stripe_key()
 if not stripe_available():raise RuntimeError('Stripe API credentials are not configured')
 try:
  response=httpx.get('https://api.stripe.com/v1/'+path,auth=(secret,''),timeout=20)
  if response.status_code>=400:raise RuntimeError('Stripe could not verify this checkout session')
  return response.json()
 except httpx.HTTPError as exc:raise RuntimeError('Stripe checkout verification is temporarily unavailable') from exc

def reconcile_checkout(user_id,session_id):
 if not re.fullmatch(r'cs_(?:test_|live_)?[A-Za-z0-9]{8,200}',session_id):raise ValueError('Invalid checkout session')
 session=stripe_get('checkout/sessions/'+session_id)
 if session.get('mode')!='subscription' or str(session.get('client_reference_id'))!=str(user_id):
  raise ValueError('Checkout session does not belong to this account')
 subscription_id=session.get('subscription')
 if not subscription_id:return {'active':False,'payment_status':session.get('payment_status','unpaid')}
 subscription=stripe_get('subscriptions/'+subscription_id)
 meta=subscription.get('metadata') or {}
 if str(meta.get('user_id'))!=str(user_id) or meta.get('plan_code') not in PLANS:
  raise ValueError('Subscription ownership could not be verified')
 event={'id':'evt_reconcile_'+hashlib.sha256((session_id+subscription_id).encode()).hexdigest()[:32],
        'type':'customer.subscription.updated','created':int(time.time()),'data':{'object':subscription}}
 apply_stripe_event(event)
 return {'active':access(user_id)['active'],'payment_status':session.get('payment_status','unpaid')}

def billing_portal(user_id):
 with storage.connect() as db:
  customer=db.execute('SELECT provider_customer_id FROM aneira_subscriptions WHERE user_id=? AND provider_customer_id IS NOT NULL ORDER BY updated DESC LIMIT 1',(user_id,)).fetchone()
 if not customer:raise ValueError('No subscription has been linked to this account')
 base=os.environ.get('ANEIRA_PUBLIC_URL','https://amiera-qzt4.onrender.com').rstrip('/')
 return stripe_call('billing_portal/sessions',{'customer':customer['provider_customer_id'],'return_url':base+'/#dashboard'})['url']

def verified_event(raw,signature):
 secret=os.environ.get('ANEIRA_STRIPE_WEBHOOK_SECRET','')
 if not secret:raise ValueError('Webhook endpoint not configured')
 components={}
 for part in (signature or '').split(','):
  if '=' in part:
   k,v=part.split('=',1);components.setdefault(k,[]).append(v)
 try:t=int(components['t'][0])
 except (KeyError,ValueError,IndexError):raise ValueError('Missing webhook signature')
 if abs(time.time()-t)>300:raise ValueError('Webhook timestamp is outside tolerance')
 message=str(t).encode()+b'.'+raw
 check=hmac.new(secret.encode(),message,hashlib.sha256).hexdigest()
 if not any(hmac.compare_digest(check,value) for value in components.get('v1',[])):raise ValueError('Invalid webhook signature')
 return json.loads(raw)

def apply_stripe_event(event):
 ev_id=event.get('id','');typ=event.get('type','')
 if not re.fullmatch(r'evt_[\w-]{4,200}',ev_id):raise ValueError('Invalid event identifier')
 if typ not in ('customer.subscription.created','customer.subscription.updated','customer.subscription.deleted','checkout.session.completed','invoice.paid','invoice.payment_failed'):
  return False
 obj=event.get('data',{}).get('object',{})
 with storage.connect() as db:
  db.execute('BEGIN IMMEDIATE')
  if db.execute('SELECT 1 FROM aneira_webhook_events WHERE event_id=?',(ev_id,)).fetchone():return False
  if typ.startswith('customer.subscription.'):
   meta=obj.get('metadata') or {};plan_code=meta.get('plan_code')
   try:owner=int(meta.get('user_id',0))
   except (ValueError,TypeError):owner=0
   row=db.execute('SELECT user_id,plan_code,event_created FROM aneira_subscriptions WHERE provider_subscription_id=?',(obj.get('id'),)).fetchone()
   event_created=int(event.get('created') or 0)
   if row and event_created and row['event_created'] and event_created < row['event_created']:
    db.execute('INSERT INTO aneira_webhook_events(event_id,received) VALUES(?,?)',(ev_id,time.time()))
    return False
   if row and not (owner and plan_code):owner=row['user_id'];plan_code=row['plan_code']
   if owner and plan_code in PLANS and db.execute('SELECT 1 FROM users WHERE id=?',(owner,)).fetchone():
    if (meta.get('aneira_trial')=='24_hour') and obj.get('status')=='trialing':
     started=float(obj.get('trial_start') or time.time());expires=float(obj.get('trial_end') or started+86400)
     db.execute('INSERT OR IGNORE INTO aneira_free_trials(user_id,started,expires) VALUES(?,?,?)',(owner,started,expires))
    status='canceled' if typ=='customer.subscription.deleted' else obj.get('status','incomplete')
    if status not in ('active','trialing','past_due','unpaid','incomplete','incomplete_expired','canceled','paused'):
     status='incomplete'
    end=obj.get('current_period_end')
    if end is None:end=(obj.get('items') or {}).get('data',[{}])[0].get('current_period_end')
    db.execute('''INSERT INTO aneira_subscriptions(provider_subscription_id,user_id,provider_customer_id,plan_code,status,period_end,updated,event_created)
      VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(provider_subscription_id) DO UPDATE SET
      provider_customer_id=excluded.provider_customer_id,status=excluded.status,period_end=excluded.period_end,updated=excluded.updated,event_created=excluded.event_created''',
      (obj['id'],owner,obj.get('customer'),plan_code,status,end,time.time(),event_created))
    if PLANS[plan_code]['kind']=='organization':
     name=(meta.get('organization_name') or 'Organization').strip()[:100]
     db.execute('''INSERT INTO aneira_organizations(subscription_id,owner_id,organization_name,seat_limit,created)
       VALUES(?,?,?,?,?) ON CONFLICT(subscription_id) DO UPDATE SET seat_limit=excluded.seat_limit''',
       (obj['id'],owner,name,PLANS[plan_code]['seats'],time.time()))
  elif typ=='checkout.session.completed':
   # No access from a redirect or checkout event; only authoritative subscription status grants access.
   pass
  elif typ in ('invoice.paid','invoice.payment_failed'):
   # Subscriptions are updated by customer.subscription.* authoritative status events.
   pass
  db.execute('INSERT INTO aneira_webhook_events(event_id,received) VALUES(?,?)',(ev_id,time.time()))
 return True

def platform_membership_overview():
 """Platform-admin reporting: aggregate commercial entitlements only, never private responses."""
 with storage.connect() as db:
  subscriptions=db.execute("SELECT plan_code,status FROM aneira_subscriptions").fetchall()
  organizations=db.execute("""SELECT o.organization_name,o.seat_limit,s.status,s.plan_code,
   (SELECT COUNT(*) FROM aneira_codes c WHERE c.organization_id=o.id AND c.revoked=0) AS seats_issued
   FROM aneira_organizations o JOIN aneira_subscriptions s ON o.subscription_id=s.provider_subscription_id ORDER BY o.created DESC LIMIT 200""").fetchall()
  counts={k:0 for k in PLANS}
  active=[x for x in subscriptions if x['status'] in ACTIVE and x['plan_code'] in PLANS]
  trials=db.execute('SELECT COUNT(*) AS total, COALESCE(SUM(CASE WHEN expires>? THEN 1 ELSE 0 END),0) AS active FROM aneira_free_trials',(time.time(),)).fetchone()
  for row in active:counts[row['plan_code']]+=1
  recurring_monthly_equivalent=sum(PLANS[x['plan_code']]['cents']/(12 if PLANS[x['plan_code']]['interval']=='year' else 1) for x in active)/100
  annual_contract_value=sum(PLANS[x['plan_code']]['cents']*(12 if PLANS[x['plan_code']]['interval']=='month' else 1) for x in active)/100
  seats=sum(PLANS[x['plan_code']]['seats'] for x in active if PLANS[x['plan_code']]['kind']=='organization')
 return {'active_trials':trials['active'],'total_trials_issued':trials['total'],'active_subscriptions':len(active),'active_individuals':sum(counts[k] for k in PLANS if PLANS[k]['kind']=='individual'),
  'active_organizations':sum(counts[k] for k in PLANS if PLANS[k]['kind']=='organization'),
  'organization_seats_purchased':seats,'monthly_recurring_equivalent_usd':round(recurring_monthly_equivalent,2),
  'annualized_contract_value_usd':round(annual_contract_value,2),'plan_counts':counts,
  'organizations':[dict(r) for r in organizations],
  'revenue_note':'Contracted value based on active subscriptions, not payment settlement or realized cash revenue.'}

def summary_for_user(user_id):
 return {'access':access(user_id),'organizations':owned_organizations(user_id),'stripe_ready':stripe_available()}
