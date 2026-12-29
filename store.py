import sqlite3,json,os,copy,time
from pathlib import Path
from defaults import DEFAULT
ROOT=Path(os.getenv('DATA_DIR','data')); ROOT.mkdir(parents=True,exist_ok=True)
DB=sqlite3.connect(ROOT/'alpine.sqlite3')
DB.execute('PRAGMA journal_mode=WAL')
DB.execute('CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
DB.execute('CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, ts INTEGER, kind TEXT, detail TEXT)')
DB.commit()
def get(key,default=None):
    r=DB.execute('SELECT value FROM kv WHERE key=?',(key,)).fetchone()
    return json.loads(r[0]) if r else copy.deepcopy(default)
def put(key,value):
    with DB: DB.execute('INSERT INTO kv VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(key,json.dumps(value,ensure_ascii=False)))
def config():
    data=get('config',DEFAULT)
    for key,val in DEFAULT.items():
        if key not in data:data[key]=copy.deepcopy(val)
    for key,val in DEFAULT['audit_routes'].items():data['audit_routes'].setdefault(key,val)
    for key,val in DEFAULT['verification'].items():data['verification'].setdefault(key,val)
    for key,val in DEFAULT['emoji_ids'].items():data['emoji_ids'].setdefault(key,val)
    return data
def record(kind,detail,ts=None):
    with DB: DB.execute('INSERT INTO events(ts,kind,detail) VALUES(?,?,?)',(int(ts if ts is not None else time.time()),kind,str(detail)))
def recent():
    return [dict(ts=r[0],kind=r[1],detail=r[2]) for r in DB.execute('SELECT ts,kind,detail FROM events ORDER BY id DESC LIMIT 100')]
def stats():
    t=list(get('tickets',{}).values())
    return dict(total=len(t),open=sum(x['state']!='closed' for x in t),closed=sum(x['state']=='closed' for x in t),claimed=sum(bool(x.get('claim')) and x['state']!='closed' for x in t),submitted=sum(bool(x.get('submitted')) for x in t),by_type={k:sum(x['type']==k for x in t) for k in DEFAULT['tickets']})
