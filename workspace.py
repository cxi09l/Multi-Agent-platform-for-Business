"""Local YRVAL OS workspace, one organization per installation."""
import hashlib
import json
import os
import re
import secrets
import sqlite3
import time
from contextlib import closing
from http.cookies import SimpleCookie
from urllib.parse import urlparse

import server as core

DB = core.DB.parent / 'yrval.sqlite'
ROLES = {'Owner': ['run', 'manage', 'invite', 'settings'],
         'Administrator': ['run', 'manage', 'invite'],
         'Executive': ['run', 'manage'], 'Department Head': ['run'],
         'Employee': ['run'], 'Guest': []}
DEFAULT_URL = core.ENDPOINT or 'https://api.openai.com/v1/chat/completions'


def require(ok, code='invalid'):
    if not ok:
        raise ValueError(code)


def field(obj, name, limit=80):
    val = obj.get(name)
    require(isinstance(val, str) and 0 < len(val.strip()) <= limit)
    return val.strip()


def address(data):
    email = field(data, 'email', 254).lower()
    require(re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email), 'email')
    return email


def digest(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


def password(value, salt):
    require(isinstance(value, str) and 12 <= len(value) <= 256, 'password')
    return hashlib.scrypt(value.encode(), salt=salt, n=32768, r=8, p=3, maxmem=67108864)


def connect():
    DB.parent.mkdir(exist_ok=True)
    db = sqlite3.connect(DB, timeout=10)
    db.row_factory = sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS org(id INTEGER PRIMARY KEY CHECK(id=1), body TEXT);
    CREATE TABLE IF NOT EXISTS people(email TEXT PRIMARY KEY, name TEXT, role TEXT, dept TEXT,
        salt BLOB, verifier BLOB);
    CREATE TABLE IF NOT EXISTS tickets(token TEXT PRIMARY KEY, email TEXT UNIQUE, role TEXT,
        dept TEXT, expires INTEGER);
    CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, email TEXT, expires INTEGER);
    CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY, email TEXT, body TEXT);
    """)
    return db


def auth(db, token):
    return db.execute('SELECT p.* FROM people p JOIN sessions s ON p.email=s.email '
                      'WHERE s.token=? AND s.expires>?', (digest(token), time.time())).fetchone()


def invite(db, data, org, owner):
    email = address(data)
    dept, role = data['dept'], data['role']
    require(dept in org['departments'] and role in org['roles'] and role != 'Owner')
    require(owner or role in ('Guest', 'Employee'), 'denied')
    require(not db.execute('SELECT 1 FROM people WHERE email=?', (email,)).fetchone(), 'exists')
    token = secrets.token_urlsafe(32)
    db.execute('INSERT OR REPLACE INTO tickets VALUES(?,?,?,?,?)',
               (digest(token), email, role, dept, time.time()+172800))
    return token


def provider(data):
    model = data.get('model', '').strip()
    require(len(model) <= 120)
    return model


def agent(data, org):
    dept = data.get('dept')
    require(dept in org['departments'])
    return dict(name=field(data, 'name', 60), dept=dept, instruction=field(data, 'instruction', 2000))


def dispatch(db, path, data, cookie):
    row = db.execute('SELECT body FROM org').fetchone()
    org = json.loads(row[0]) if row else None
    user = auth(db, cookie)
    now = time.time()
    if path == '/state':
        result = dict(setup=not org, endpoint=DEFAULT_URL, defaultModel=core.MODEL)
        if not user:
            return result
        email = user['email']
        perms = org['roles'][user['role']]
        result.update(org, me={k: user[k] for k in ('email','name','role','dept')},
                      perms=perms, keyed=bool(core.KEY), history=[json.loads(r[0]) for r in
                      db.execute('SELECT body FROM reports WHERE email=? ORDER BY id DESC LIMIT 20',(email,))])
        if 'invite' in perms:
            result['people'] = [dict(r) for r in db.execute('SELECT name,email,role,dept FROM people')]
            result['pending'] = [dict(r) for r in db.execute(
                'SELECT email,role,dept FROM tickets WHERE expires>?',(now,))]
        if 'manage' not in perms:
            result['agents'] = [{k:v for k,v in a.items() if k != 'instruction'} for a in org['agents']]
        return result
    if path == '/logout':
        db.execute('DELETE FROM sessions WHERE token=?',(digest(cookie),))
        return {'cookie':''}
    if path in ('/setup','/join','/login'):
        email = address(data)
        ticket = None
        if path == '/login':
            person = db.execute('SELECT * FROM people WHERE email=?',(email,)).fetchone()
            proof = password(data['password'], person['salt'] if person else bytes(16))
            require(person and secrets.compare_digest(proof, person['verifier']), 'credentials')
        else:
            name = field(data,'name')
            if path == '/setup':
                require(not org, 'exists')
                departments = data['departments']
                require(isinstance(departments,list) and 1 <= len(departments) <= 8 and
                        len(set(departments)) == len(departments) and
                        all(isinstance(d,str) and 0 < len(d.strip()) <= 60 for d in departments),'departments')
                logo = data.get('logo','')
                require(not logo or re.fullmatch(r'data:image/(png|jpeg|webp);base64,[A-Za-z0-9+/=]{1,140000}',logo),'logo')
                org = dict(company=field(data,'company'), departments=departments, logo=logo,
                           model=provider(data), roles=ROLES)
                org['agents'] = [agent(a,org) for a in data['agents']]
                require(1 <= len(org['agents']) <= 8 and len(set(a['name'] for a in org['agents']))==len(org['agents']))
                db.execute('INSERT INTO org VALUES(1,?)',(json.dumps(org),))
                role,dept = 'Owner', departments[0]
            else:
                token = digest(field(data,'token'))
                link = db.execute('SELECT * FROM tickets WHERE token=? AND email=? AND expires>?',
                                  (token,email,now)).fetchone()
                require(link,'ticket')
                role,dept = link['role'],link['dept']
                require(db.execute('DELETE FROM tickets WHERE token=?',(token,)).rowcount,'ticket')
            salt = os.urandom(16)
            db.execute('INSERT INTO people VALUES(?,?,?,?,?,?)',
                       (email,name,role,dept,salt,password(data['password'],salt)))
            if path == '/setup':
                if data.get('invite'):
                    ticket = invite(db,data['invite'],org,True)
                if core.DB.exists():
                    for report in core.history():
                        db.execute('INSERT INTO reports(email,body) VALUES(?,?)',(email,json.dumps(report)))
        sid = secrets.token_urlsafe(32)
        db.execute('DELETE FROM sessions WHERE expires<=?',(now,))
        db.execute('INSERT INTO sessions VALUES(?,?,?)',(digest(sid),email,now+43200))
        return dict(cookie=sid,ticket=ticket)
    require(user,'credentials')
    perms = org['roles'][user['role']]
    owner = user['role']=='Owner'
    if path == '/invite':
        require('invite' in perms,'denied')
        return dict(ticket=invite(db,data,org,owner))
    if path == '/revoke':
        require('invite' in perms,'denied')
        db.execute('DELETE FROM tickets WHERE email=?',(address(data),))
        return {}
    if path in ('/agent','/role','/provider'):
        db.execute('BEGIN IMMEDIATE')
        org = json.loads(db.execute('SELECT body FROM org').fetchone()[0])
        if path == '/agent':
            require('manage' in perms,'denied')
            a = agent(data,org)
            old = data.get('old')
            agents = org['agents']
            require(not any(x['name']==a['name'] and x['name']!=old for x in agents),'exists')
            if old:
                idx = [x['name'] for x in agents].index(old)
                agents[idx] = a
            else:
                require(len(agents)<32)
                agents.append(a)
        elif path == '/role':
            require(owner,'denied')
            name = field(data,'name',40)
            require(name not in ROLES and name not in ('__proto__','constructor','prototype'))
            require(set(data['permissions']) <= {'invite','manage','run'})
            org['roles'][name] = data['permissions']
        else:
            require(owner,'denied')
            org['model'] = provider(data)
        db.execute('UPDATE org SET body=?',(json.dumps(org),))
        return {}
    if path == '/draft':
        require('manage' in perms and data.get('approved') is True and org['model'],'denied')
        return dict(text=core.ask('Draft concise system instructions for a business assistant. '
                                 'Return instructions only.',field(data,'description',1000),org['model'],data.get('lang'))[:2000])
    require('run' in perms,'denied')
    if path == '/inspect':
        return dict(names=list(core.analyze(data['csv'])))
    if path == '/run':
        staff = {a['name']:a for a in org['agents']}
        if data['mode']=='ai':
            require(org['model'] and all(n in staff for n in data['team']))
        result = core.run(data,org['model'],staff)
        db.execute('INSERT INTO reports(email,body) VALUES(?,?)',(user['email'],json.dumps(result)))
        return result
    raise ValueError('invalid')


class Handler(core.BaseHTTPRequestHandler):
    def send(self, value, mime='application/json', code=200):
        sid = value.pop('cookie',None) if isinstance(value,dict) else None
        raw = value if isinstance(value,bytes) else json.dumps(value).encode()
        self.send_response(code)
        if sid is not None:
            self.send_header('Set-Cookie',f'yrval={sid}; Path=/; HttpOnly; SameSite=Strict; Max-Age={43200 if sid else 0}')
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(raw)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(raw)

    def serve(self):
        host = self.headers.get('Host')
        if host not in (f'localhost:{core.PORT}',f'127.0.0.1:{core.PORT}'):
            return self.send({},code=403)
        data = {}
        if self.command=='GET':
            files = {'/':('index.html','text/html'),'/app.js':('app.js','text/javascript'),
                     '/style.css':('style.css','text/css'),'/example.csv':('example.csv','text/csv'),
                     '/sample.csv':('sample.csv','text/csv')}
            if self.path in files:
                name,mime=files[self.path]
                return self.send((core.STATIC/name).read_bytes(),mime)
            if self.path!='/state':
                return self.send({},code=404)
        else:
            if self.headers.get('Origin')!='http://'+host or self.headers.get('Content-Type')!='application/json':
                return self.send({},code=403)
        try:
            if self.command=='POST':
                size=int(self.headers.get('Content-Length',0))
                require(0<size<=210000)
                data=json.loads(self.rfile.read(size))
                require(isinstance(data,dict))
            cookies=SimpleCookie(self.headers.get('Cookie',''))
            cookie=cookies['yrval'].value if 'yrval' in cookies else ''
            key=data.get('key','')
            require(isinstance(key,str) and len(key)<1000 and key.isascii() and key.isprintable())
            with closing(connect()) as db, db:
                result=dispatch(db,self.path,data,cookie)
            if self.path in ('/setup','/provider') and key:
                core.KEY=key
            self.send(result)
        except (ValueError,TypeError,AttributeError,KeyError,sqlite3.IntegrityError,core.csv.Error) as e:
            msg=str(e)
            self.send({'error':msg if re.fullmatch('[a-z]{3,15}',msg) else 'invalid'},code=400)
        except Exception:
            self.send({'error':'failed'},code=502)

    do_GET=do_POST=serve


if __name__=='__main__':
    core.ENDPOINT=DEFAULT_URL
    print(f'YRVAL OS http://127.0.0.1:{core.PORT}',flush=True)
    core.ThreadingHTTPServer((os.getenv('BIND','127.0.0.1'),core.PORT),Handler).serve_forever()

