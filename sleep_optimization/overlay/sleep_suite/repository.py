"""ANEIRA Sleep Suite SQLite repository. Additive tables; existing app DB and login retained."""
from __future__ import annotations
import json,sqlite3,math,os
from pathlib import Path
from datetime import datetime,timezone
from contextlib import contextmanager
from .catalog import ENVIRONMENTS_BY_ID,MASTER_STEM_IDS

DEFAULT_SETTINGS={'last_environment_id':'rain_midnight_glass','timer_minutes':45,'fade_out_seconds':60,'warmth_lpf_hz':1200,'circadian_amber':True,'wind_down_arc':True,'dimmer_level':1.0,'rescue_environment_id':'noise_pure_stillness'}
FIELDS=set(DEFAULT_SETTINGS)
MIX_KEYS=('primary','secondary','mask','harmonic')

def iso():return datetime.now(timezone.utc).isoformat()
def bounded_float(value,low,high):
    n=float(value)
    if not math.isfinite(n):raise ValueError('Value must be finite')
    return max(low,min(high,n))
class SleepSuiteRepository:
    def __init__(self,path):
        self.path=str(path)
        if os.environ.get('ANEIRA_DB_BACKEND','sqlite').lower() != 'postgres':
            Path(path).parent.mkdir(parents=True,exist_ok=True)
        self.init_schema()
    @contextmanager
    def connect(self):
        if os.environ.get('ANEIRA_DB_BACKEND','sqlite').lower() == 'postgres':
            import storage
            with storage.connect() as db:
                yield db
            return
        db=sqlite3.connect(self.path,timeout=20)
        db.row_factory=sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('PRAGMA busy_timeout=20000')
        try:yield db;db.commit()
        except Exception:db.rollback();raise
        finally:db.close()
    def init_schema(self):
        with self.connect() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS sleep_user_settings(user_id TEXT PRIMARY KEY,last_environment_id TEXT NOT NULL,timer_minutes INTEGER NOT NULL,fade_out_seconds INTEGER NOT NULL,warmth_lpf_hz INTEGER NOT NULL,circadian_amber INTEGER NOT NULL,wind_down_arc INTEGER NOT NULL,dimmer_level REAL NOT NULL,rescue_environment_id TEXT NOT NULL,updated_at TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS sleep_last_mix(user_id TEXT PRIMARY KEY,environment_id TEXT NOT NULL,mix_json TEXT NOT NULL,warmth_lpf_hz INTEGER NOT NULL,last_played_environment_id TEXT);
                CREATE TABLE IF NOT EXISTS sleep_favorites(user_id TEXT NOT NULL,environment_id TEXT NOT NULL,created_at TEXT NOT NULL,PRIMARY KEY(user_id,environment_id));
                CREATE TABLE IF NOT EXISTS sleep_custom_mixes(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id TEXT NOT NULL,name TEXT NOT NULL,base_environment_id TEXT NOT NULL,mix_json TEXT NOT NULL,warmth_lpf_hz INTEGER NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS ix_sleep_mixes_owner ON sleep_custom_mixes(user_id,updated_at DESC);
                CREATE TABLE IF NOT EXISTS sleep_sessions(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id TEXT NOT NULL,environment_id TEXT NOT NULL,custom_mix_id INTEGER,timer_minutes INTEGER NOT NULL,duration_listened_sec INTEGER NOT NULL,used_oled_blackout INTEGER NOT NULL,used_rescue_mode INTEGER NOT NULL,rest_rating INTEGER,created_at TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS ix_sleep_sessions_owner ON sleep_sessions(user_id,created_at DESC);
            ''')
    def get_settings(self,uid):
        with self.connect() as db:
            r=db.execute('SELECT * FROM sleep_user_settings WHERE user_id=?',(str(uid),)).fetchone()
        if not r:return dict(DEFAULT_SETTINGS)
        out={k:r[k] for k in DEFAULT_SETTINGS}
        for k in ('circadian_amber','wind_down_arc'):out[k]=bool(out[k])
        for k in ('last_environment_id','rescue_environment_id'):
            if out[k] not in ENVIRONMENTS_BY_ID:out[k]=DEFAULT_SETTINGS[k]
        return out
    def save_settings(self,uid,patch):
        if not isinstance(patch,dict):raise ValueError('Invalid settings object')
        x=self.get_settings(uid)
        for k,v in patch.items():
            if k in FIELDS and v is not None:x[k]=v
        for k in ('last_environment_id','rescue_environment_id'):
            if x[k] not in ENVIRONMENTS_BY_ID:raise ValueError('Unknown environment')
        x['timer_minutes']=max(0,min(480,int(x['timer_minutes'])))
        x['fade_out_seconds']=max(15,min(300,int(x['fade_out_seconds'])))
        x['warmth_lpf_hz']=max(260,min(3200,int(x['warmth_lpf_hz'])))
        x['dimmer_level']=bounded_float(x['dimmer_level'],0,1)
        x['wind_down_arc']=bool(x['wind_down_arc'])
        x['circadian_amber']=bool(x['circadian_amber'])
        names=list(DEFAULT_SETTINGS)
        with self.connect() as db:
            db.execute('''INSERT INTO sleep_user_settings(user_id,last_environment_id,timer_minutes,fade_out_seconds,warmth_lpf_hz,circadian_amber,wind_down_arc,dimmer_level,rescue_environment_id,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(user_id) DO UPDATE SET last_environment_id=excluded.last_environment_id,timer_minutes=excluded.timer_minutes,fade_out_seconds=excluded.fade_out_seconds,warmth_lpf_hz=excluded.warmth_lpf_hz,circadian_amber=excluded.circadian_amber,wind_down_arc=excluded.wind_down_arc,dimmer_level=excluded.dimmer_level,rescue_environment_id=excluded.rescue_environment_id,updated_at=excluded.updated_at''',
                [str(uid)]+[int(x[k]) if k in ('wind_down_arc','circadian_amber') else x[k] for k in names]+[iso()])
        return self.get_settings(uid)
    def favorites(self,uid):
        with self.connect() as db:return [r['environment_id'] for r in db.execute('SELECT environment_id FROM sleep_favorites WHERE user_id=? ORDER BY created_at DESC',(str(uid),)) if r['environment_id'] in ENVIRONMENTS_BY_ID]
    def toggle_favorite(self,uid,eid):
        if eid not in ENVIRONMENTS_BY_ID:raise ValueError('Unknown environment')
        with self.connect() as db:
            if db.execute('SELECT 1 FROM sleep_favorites WHERE user_id=? AND environment_id=?',(str(uid),eid)).fetchone():
                db.execute('DELETE FROM sleep_favorites WHERE user_id=? AND environment_id=?',(str(uid),eid));return False
            db.execute('INSERT INTO sleep_favorites VALUES(?,?,?)',(str(uid),eid,iso()));return True
    def mixes(self,uid):
        with self.connect() as db:rows=db.execute('SELECT * FROM sleep_custom_mixes WHERE user_id=? ORDER BY updated_at DESC LIMIT 30',(str(uid),)).fetchall()
        return [dict(id=r['id'],name=r['name'],base_environment_id=r['base_environment_id'],mix=json.loads(r['mix_json']),warmth_lpf_hz=r['warmth_lpf_hz'],updated_at=r['updated_at']) for r in rows]
    def clean_mix(self,eid,mix,warmth):
        if eid not in ENVIRONMENTS_BY_ID:raise ValueError('Unknown environment')
        if not isinstance(mix,dict):raise ValueError('Invalid mix')
        audio=ENVIRONMENTS_BY_ID[eid]['audio']
        clean={k:round(bounded_float(mix.get(k,audio['default_mix'][k]),0,1),3) for k in MIX_KEYS}
        clean['mask_color']=mix.get('mask_color') if mix.get('mask_color') in ('brown','pink','green') else audio['mask_color']
        sec=mix.get('secondary_stem')
        clean['secondary_stem']=sec if sec in MASTER_STEM_IDS else audio['secondary_stem']
        return clean,int(bounded_float(warmth,260,3200))
    def get_last_mix(self,uid):
        with self.connect() as db:
            row=db.execute('SELECT * FROM sleep_last_mix WHERE user_id=?',(str(uid),)).fetchone()
        if not row or row['environment_id'] not in ENVIRONMENTS_BY_ID:return None
        return dict(base_environment_id=row['environment_id'],mix=json.loads(row['mix_json']),warmth_lpf_hz=row['warmth_lpf_hz'],last_played_environment_id=row['last_played_environment_id'])
    def save_last_mix(self,uid,eid,mix,warmth,last_played=None):
        clean,warmth=self.clean_mix(eid,mix,warmth)
        if last_played is not None and last_played not in ENVIRONMENTS_BY_ID:raise ValueError('Unknown last-played environment')
        with self.connect() as db:
            db.execute('INSERT INTO sleep_last_mix(user_id,environment_id,mix_json,warmth_lpf_hz,last_played_environment_id) VALUES(?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET environment_id=excluded.environment_id,mix_json=excluded.mix_json,warmth_lpf_hz=excluded.warmth_lpf_hz,last_played_environment_id=COALESCE(excluded.last_played_environment_id,sleep_last_mix.last_played_environment_id)',(str(uid),eid,json.dumps(clean),warmth,last_played))
        return self.get_last_mix(uid)
    def validate_name(self,name):
        if not isinstance(name,str) or not name.strip() or len(name)>60:raise ValueError('Invalid mix name')
        return name.strip()
    def create_mix(self,uid,name,eid,mix,warmth):
        name=self.validate_name(name);clean,warmth=self.clean_mix(eid,mix,warmth)
        if len(self.mixes(uid))>=30:raise ValueError('Maximum 30 saved mixes')
        now=iso()
        with self.connect() as db:
            cursor=db.execute('INSERT INTO sleep_custom_mixes(user_id,name,base_environment_id,mix_json,warmth_lpf_hz,created_at,updated_at) VALUES(?,?,?,?,?,?,?)',(str(uid),name,eid,json.dumps(clean),warmth,now,now))
            mixid=cursor.lastrowid
        return dict(id=mixid,name=name,base_environment_id=eid,mix=clean,warmth_lpf_hz=warmth,updated_at=now)
    def update_mix(self,uid,mixid,patch):
        with self.connect() as db:
            row=db.execute('SELECT * FROM sleep_custom_mixes WHERE user_id=? AND id=?',(str(uid),int(mixid))).fetchone()
            if not row:return None
            name=self.validate_name(patch.get('name',row['name']));eid=patch.get('base_environment_id',row['base_environment_id'])
            clean,warmth=self.clean_mix(eid,patch.get('mix',json.loads(row['mix_json'])),patch.get('warmth_lpf_hz',row['warmth_lpf_hz']))
            now=iso()
            db.execute('UPDATE sleep_custom_mixes SET name=?,base_environment_id=?,mix_json=?,warmth_lpf_hz=?,updated_at=? WHERE user_id=? AND id=?',(name,eid,json.dumps(clean),warmth,now,str(uid),int(mixid)))
        return dict(id=int(mixid),name=name,base_environment_id=eid,mix=clean,warmth_lpf_hz=warmth,updated_at=now)
    def delete_mix(self,uid,mixid):
        with self.connect() as db:return db.execute('DELETE FROM sleep_custom_mixes WHERE user_id=? AND id=?',(str(uid),int(mixid))).rowcount>0
    def log(self,uid,data):
        eid=data['environment_id']
        if eid not in ENVIRONMENTS_BY_ID:raise ValueError('Unknown environment')
        mixid=data.get('custom_mix_id')
        if mixid is not None:
            with self.connect() as db:
                if not db.execute('SELECT 1 FROM sleep_custom_mixes WHERE id=? AND user_id=?',(mixid,str(uid))).fetchone():raise ValueError('Invalid custom mix')
        rating=data.get('rest_rating')
        if rating is not None and rating not in (1,2,3,4,5):raise ValueError('Invalid rest rating')
        with self.connect() as db:
            c=db.execute('INSERT INTO sleep_sessions(user_id,environment_id,custom_mix_id,timer_minutes,duration_listened_sec,used_oled_blackout,used_rescue_mode,rest_rating,created_at) VALUES(?,?,?,?,?,?,?,?,?)',(
              str(uid),eid,mixid,int(bounded_float(data.get('timer_minutes',45),0,480)),int(bounded_float(data.get('duration_listened_sec',0),0,43200)),int(bool(data.get('used_oled_blackout',False))),int(bool(data.get('used_rescue_mode',False))),rating,iso()))
            return c.lastrowid
