"""Encrypted SQLite data store, secure password hashes, opaque persistent sessions."""
import os,json,hmac,hashlib,secrets,sqlite3,time,base64
from pathlib import Path
from cryptography.fernet import Fernet
DB_PATH=os.environ.get('ANEIRA_DATABASE') or (str(Path('/var/data/aneira.sqlite3')) if Path('/var/data').is_dir() else str(Path(__file__).parent/'runtime'/'aneira.sqlite3'))
KEY=os.environ.get('ANEIRA_ENCRYPTION_KEY')
if not KEY:
 raise RuntimeError('Set ANEIRA_ENCRYPTION_KEY to a stable Fernet key; refusing to start without encryption')
FERNET=Fernet(KEY.encode())
SESSION_AGE=60*60*24*7

def connect():
 if os.environ.get('ANEIRA_DB_BACKEND','sqlite').lower() == 'postgres':
  from postgres_compat import connect as postgres_connect
  return postgres_connect()
 p=Path(DB_PATH);p.parent.mkdir(parents=True,exist_ok=True)
 c=sqlite3.connect(str(p));c.row_factory=sqlite3.Row
 c.execute('PRAGMA foreign_keys=ON');c.execute('PRAGMA journal_mode=WAL');return c

def init():
 with connect() as c:
  c.executescript('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL,created REAL NOT NULL);
  CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,expires REAL NOT NULL);
  CREATE TABLE IF NOT EXISTS records(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,kind TEXT NOT NULL,item_key TEXT NOT NULL,payload BLOB NOT NULL,updated REAL NOT NULL, UNIQUE(user_id,kind,item_key));
  CREATE TABLE IF NOT EXISTS resets(token_hash TEXT PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,expires REAL NOT NULL,used INTEGER DEFAULT 0);
  CREATE INDEX IF NOT EXISTS records_owner ON records(user_id,kind);
  CREATE INDEX IF NOT EXISTS sessions_owner ON sessions(user_id);
  ''')
 migrate_and_bootstrap()


def migrate_and_bootstrap():
 """Safe additive migration for the existing account database."""
 with connect() as c:
  columns={row['name'] for row in c.execute('PRAGMA table_info(users)')}
  if 'role' not in columns:c.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'user'")
  if 'disabled' not in columns:c.execute('ALTER TABLE users ADD COLUMN disabled INTEGER NOT NULL DEFAULT 0')
  admin_email=os.environ.get('ANEIRA_ADMIN_EMAIL','').strip().lower()
  admin_password=os.environ.get('ANEIRA_ADMIN_PASSWORD','')
  if admin_email and admin_password:
   if '@' not in admin_email or len(admin_password)<8:
    raise RuntimeError('Admin setup requires valid ANEIRA_ADMIN_EMAIL and password at least 8 characters')
   user=c.execute('SELECT id,role,password_hash FROM users WHERE email=?',(admin_email,)).fetchone()
   if not user:
    c.execute("INSERT INTO users(email,password_hash,created,role,disabled) VALUES(?,?,?,'admin',0)",(admin_email,pw_hash(admin_password,for_admin=True),time.time()))
   else:
    # Restore the designated owner's password from the ALREADY CONFIGURED
    # ANEIRA_ADMIN_PASSWORD, once only. No new Render variables are required.
    # Keep the same user ID, records, membership, and existing customer accounts.
    c.execute('CREATE TABLE IF NOT EXISTS admin_bootstrap_repair (id INTEGER PRIMARY KEY CHECK(id=1), completed REAL NOT NULL)')
    repaired=c.execute('SELECT id FROM admin_bootstrap_repair WHERE id=1').fetchone()
    if not repaired:
     # PostgreSQL cutover must NEVER reset a migrated owner's password hash.
     # The historical SQLite bootstrap behavior remains unchanged.
     if os.environ.get('ANEIRA_DB_BACKEND','sqlite').lower() != 'postgres':
      c.execute("UPDATE users SET password_hash=?,role='admin',disabled=0 WHERE id=?",
                (pw_hash(admin_password,for_admin=True),user['id']))
     c.execute('INSERT INTO admin_bootstrap_repair(id,completed) VALUES(1,?)',(time.time(),))
    else:
     c.execute("UPDATE users SET role='admin',disabled=0 WHERE id=?",(user['id'],))


def recover_owner_once():
 """One-time owner recovery using a new secret in Render environment."""
 owner=os.environ.get('ANEIRA_ADMIN_EMAIL','').strip().lower()
 password=os.environ.get('ANEIRA_ADMIN_RECOVERY_PASSWORD','')
 if not owner or not password:return False
 if not 8<=len(password)<=1024:raise RuntimeError('ANEIRA_ADMIN_RECOVERY_PASSWORD must be 8-1024 characters')
 with connect() as c:
  c.execute('CREATE TABLE IF NOT EXISTS owner_recovery (id INTEGER PRIMARY KEY CHECK(id=1), consumed INTEGER NOT NULL)')
  if c.execute('SELECT consumed FROM owner_recovery WHERE id=1').fetchone():return False
  user=c.execute('SELECT id FROM users WHERE lower(trim(email))=?',(owner,)).fetchone()
  if not user:raise RuntimeError('Recovery owner email does not match an existing account')
  c.execute("UPDATE users SET password_hash=?,role='admin',disabled=0 WHERE id=?",(pw_hash(password,for_admin=True),user['id']))
  c.execute('INSERT INTO owner_recovery(id,consumed) VALUES(1,1)')
 return True


def pw_hash(password,*,for_admin=False):
 if len(password)<8 or len(password)>1024:raise ValueError('Password must have at least 8 characters')
 salt=secrets.token_bytes(16);dk=hashlib.scrypt(password.encode(),salt=salt,n=2**14,r=8,p=1,dklen=32)
 return 'scrypt$'+base64.urlsafe_b64encode(salt).decode()+'$'+base64.urlsafe_b64encode(dk).decode()

def check_pw(password,stored):
 try:
  _,sa,ha=stored.split('$');salt=base64.urlsafe_b64decode(sa);expected=base64.urlsafe_b64decode(ha)
  calc=hashlib.scrypt(password.encode(),salt=salt,n=2**14,r=8,p=1,dklen=32)
  return hmac.compare_digest(calc,expected)
 except Exception:return False

def digest(token):return hashlib.sha256(token.encode()).hexdigest()

def _pg_integrity_error():
 if os.environ.get('ANEIRA_DB_BACKEND','sqlite').lower() == 'postgres':
  import psycopg
  return psycopg.IntegrityError
 return sqlite3.IntegrityError

def register(email,password):
 normalized=email.lower().strip()
 if normalized==os.environ.get('ANEIRA_ADMIN_EMAIL','').lower().strip() and normalized:
  raise ValueError('Account already exists')
 with connect() as c:
  try:
   x=c.execute('INSERT INTO users(email,password_hash,created) VALUES(?,?,?)',(normalized,pw_hash(password),time.time()))
   return x.lastrowid
  except (sqlite3.IntegrityError, _pg_integrity_error()):raise ValueError('Account already exists')

def login(email,password):
 with connect() as c:
  user=c.execute('SELECT id,password_hash,disabled FROM users WHERE email=?',(email.lower().strip(),)).fetchone()
  if not user or user['disabled'] or not check_pw(password,user['password_hash']):raise ValueError('Incorrect credentials')
  token=secrets.token_urlsafe(40);c.execute('INSERT INTO sessions VALUES(?,?,?)',(digest(token),user['id'],time.time()+SESSION_AGE));return token

def identify(token):
 if not token:return None
 with connect() as c:
  row=c.execute('SELECT s.user_id FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires>? AND u.disabled=0',(digest(token),time.time())).fetchone()
  return row['user_id'] if row else None

def logout(token):
 if token:
  with connect() as c:c.execute('DELETE FROM sessions WHERE token_hash=?',(digest(token),))

def save(uid,kind,item_key,obj):
 encoded=FERNET.encrypt(json.dumps(obj,ensure_ascii=False).encode())
 with connect() as c:c.execute('INSERT INTO records(user_id,kind,item_key,payload,updated) VALUES(?,?,?,?,?) ON CONFLICT(user_id,kind,item_key) DO UPDATE SET payload=excluded.payload,updated=excluded.updated',(uid,kind,item_key,encoded,time.time()))

def load(uid,kind,item_key):
 with connect() as c:r=c.execute('SELECT payload FROM records WHERE user_id=? AND kind=? AND item_key=?',(uid,kind,item_key)).fetchone()
 return json.loads(FERNET.decrypt(r['payload'])) if r else None

def list_records(uid,kind=None):
 with connect() as c:
  rows=c.execute('SELECT kind,item_key,payload,updated FROM records WHERE user_id=? '+('AND kind=? ' if kind else '')+'ORDER BY updated DESC',(uid,kind) if kind else (uid,)).fetchall()
 return [{'kind':r['kind'],'key':r['item_key'],'data':json.loads(FERNET.decrypt(r['payload'])),'updated':r['updated']} for r in rows]

def erase(uid,kind,key):
 with connect() as c:c.execute('DELETE FROM records WHERE user_id=? AND kind=? AND item_key=?',(uid,kind,key))

def delete_user(uid):
 with connect() as c:c.execute('DELETE FROM users WHERE id=?',(uid,))

def begin_reset(email):
 # Return token only to configured mail delivery; no user enumeration.
 with connect() as c:
  u=c.execute('SELECT id FROM users WHERE email=?',(email.lower().strip(),)).fetchone()
  if not u:return None
  token=secrets.token_urlsafe(36)
  c.execute('INSERT INTO resets(token_hash,user_id,expires) VALUES(?,?,?)',(digest(token),u['id'],time.time()+900))
  return token

def complete_reset(token,password):
 newhash=pw_hash(password)
 with connect() as c:
  r=c.execute('SELECT user_id FROM resets WHERE token_hash=? AND used=0 AND expires>?',(digest(token),time.time())).fetchone()
  if not r:raise ValueError('Invalid or expired reset link')
  uid=r['user_id'];c.execute('UPDATE users SET password_hash=? WHERE id=?',(newhash,uid));c.execute('UPDATE resets SET used=1 WHERE user_id=?',(uid,));c.execute('DELETE FROM sessions WHERE user_id=?',(uid,))


def identify_profile(token):
 if not token:return None
 with connect() as c:
  row=c.execute("SELECT u.id,u.email,u.role,u.disabled FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires>? AND u.disabled=0",(digest(token),time.time())).fetchone()
  return dict(row) if row else None

def is_admin(uid):
 with connect() as c:
  row=c.execute("SELECT role,disabled FROM users WHERE id=?",(uid,)).fetchone()
  return bool(row and row['role']=='admin' and not row['disabled'])

def admin_summary():
 with connect() as c:
  totals=c.execute("SELECT COUNT(*) AS all_accounts, SUM(CASE WHEN disabled=0 THEN 1 ELSE 0 END) AS enabled_accounts, SUM(CASE WHEN role='admin' THEN 1 ELSE 0 END) AS administrators FROM users").fetchone()
  active=c.execute('SELECT COUNT(*) FROM sessions WHERE expires>?',(time.time(),)).fetchone()[0]
  return {'accounts':int(totals['all_accounts'] or 0),'enabled_accounts':int(totals['enabled_accounts'] or 0),'administrators':int(totals['administrators'] or 0),'active_sessions':active,'database_connected':True,'persistent_storage_configured':str(DB_PATH).startswith('/var/data/')}

def admin_list_users(limit=100,offset=0):
 with connect() as c:
  rows=c.execute("SELECT u.id,u.email,u.created,u.role,u.disabled, COUNT(r.id) AS record_count FROM users u LEFT JOIN records r ON r.user_id=u.id GROUP BY u.id ORDER BY u.created DESC LIMIT ? OFFSET ?",(limit,offset)).fetchall()
 return [dict(row) for row in rows]

def admin_set_disabled(actor_uid,target_uid,disabled):
 if actor_uid==target_uid:raise ValueError('You cannot disable your own administrator account')
 with connect() as c:
  r=c.execute('SELECT id,role FROM users WHERE id=?',(target_uid,)).fetchone()
  if not r:raise ValueError('Account not found')
  if r['role']=='admin':raise ValueError('Other administrator accounts cannot be disabled from this interface')
  c.execute('UPDATE users SET disabled=? WHERE id=?',(int(disabled),target_uid))
  if disabled:c.execute('DELETE FROM sessions WHERE user_id=?',(target_uid,))
 return True


def admin_search_users(search='',limit=50,offset=0):
 search=search.strip().lower()[:254]
 with connect() as c:
  rows=c.execute("""SELECT u.id,u.email,u.created,u.role,u.disabled,
   (SELECT COUNT(*) FROM records r WHERE r.user_id=u.id) AS record_count,
   (SELECT COUNT(*) FROM aneira_subscriptions s WHERE s.user_id=u.id AND s.status='active' AND (s.period_end IS NULL OR s.period_end>?)) AS active_subscriptions,
   (SELECT COUNT(*) FROM aneira_free_trials t WHERE t.user_id=u.id AND t.expires>?) AS trial_active,
   (SELECT COUNT(*) FROM aneira_free_trials t WHERE t.user_id=u.id) AS trial_used,
   (SELECT t.expires FROM aneira_free_trials t WHERE t.user_id=u.id) AS trial_expires,
   (SELECT COUNT(*) FROM aneira_subscriptions s WHERE s.user_id=u.id) AS subscription_count
   FROM users u WHERE (?='' OR lower(u.email) LIKE ?) ORDER BY u.created DESC LIMIT ? OFFSET ?""",
   (time.time(),time.time(),search,'%'+search+'%',limit,offset)).fetchall()
 return [dict(r) for r in rows]

def admin_delete_unpaid(actor_uid,target_uid):
 if actor_uid==target_uid:raise ValueError('Cannot delete your own account')
 with connect() as c:
  c.execute('BEGIN IMMEDIATE')
  u=c.execute('SELECT id,role FROM users WHERE id=?',(target_uid,)).fetchone()
  if not u:raise ValueError('Account not found')
  if u['role']=='admin':raise ValueError('Administrator accounts are protected')
  if c.execute('SELECT 1 FROM records WHERE user_id=? LIMIT 1',(target_uid,)).fetchone():raise ValueError('Account has saved personal records; deletion is blocked')
  if c.execute('SELECT 1 FROM aneira_subscriptions WHERE user_id=? LIMIT 1',(target_uid,)).fetchone():raise ValueError('Account has billing history; deletion is blocked')
  if c.execute('SELECT 1 FROM aneira_codes WHERE redeemed_by=? OR issuer_uid=? LIMIT 1',(target_uid,target_uid)).fetchone():raise ValueError('Account has access-code history; deletion is blocked')
  c.execute('DELETE FROM users WHERE id=?',(target_uid,))
 return True

def admin_reset_password(actor_uid,target_uid):
 if actor_uid==target_uid:raise ValueError('Use your own password reset flow')
 with connect() as c:
  c.execute('BEGIN IMMEDIATE')
  u=c.execute('SELECT role FROM users WHERE id=?',(target_uid,)).fetchone()
  if not u:raise ValueError('Account not found')
  if u['role']=='admin':raise ValueError('Administrator accounts are protected')
  temporary=secrets.token_urlsafe(24)
  c.execute('UPDATE users SET password_hash=?,disabled=0 WHERE id=?',(pw_hash(temporary),target_uid))
  c.execute('DELETE FROM sessions WHERE user_id=?',(target_uid,))
 return temporary
