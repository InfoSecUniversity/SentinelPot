#!/usr/bin/env python3
"""Low-interaction defensive honeypot. Never executes received data."""
import asyncio, csv, datetime, html, hmac, io, json, os, re, socket, sqlite3, time
from pathlib import Path
DATA=Path(os.getenv('SENTINEL_DATA','/var/lib/sentinelpot'));DATA.mkdir(parents=True,exist_ok=True)
DB=DATA/'events.db';TOKEN=os.getenv('SENTINEL_TOKEN','')
with sqlite3.connect(DB) as db:db.execute('create table if not exists events (id integer primary key, ts text, service text, ip text, kind text, score integer, detail text)')
def classify(text):
 for kind,pattern,score in [('ai_probe',r'ignore previous instructions|system prompt|tool.call|function.call',8),('web_exploit',r'\.\./|/\.env|wp-admin|union select|<script',7),('command_probe',r'\b(wget|curl|bash|powershell|whoami|uname)\b',6),('credential_attempt',r'pass(word)?|authorization: basic|username',4)]:
  if re.search(pattern,text,re.I):return kind,score
 return 'probe',2
def ship(e):
 host=os.getenv('GELF_HOST','')
 if host:
  packet={'version':'1.1','host':socket.gethostname(),'short_message':e['kind'],'timestamp':time.time(),'level':4,'_ip':e['ip'],'_service':e['service'],'_detail':e['detail'][:500]}
  try:
   with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:s.sendto(json.dumps(packet).encode(),(host,int(os.getenv('GELF_PORT','12201'))))
  except OSError:pass
 for prefix in ('ARCTIC','RAPID7','SENTINEL','SYSLOG'):
  host=os.getenv(prefix+'_HOST','')
  if not host:continue
  data=(f'<134>1 {e["ts"]} {socket.gethostname()} SentinelPot - - - '+json.dumps(e)+'\n').encode()
  port=int(os.getenv(prefix+'_PORT','514'))
  try:
   if os.getenv(prefix+'_PROTO','tcp')=='udp':
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:s.sendto(data[:8000],(host,port))
   else:
    with socket.create_connection((host,port),timeout=2) as s:s.sendall(data)
  except OSError:pass
async def log(service,ip,raw):
 text=raw.decode('utf-8','replace')[:4096];kind,score=classify(text)
 e={'ts':datetime.datetime.now(datetime.timezone.utc).isoformat(),'service':service,'ip':ip,'kind':kind,'score':score,'detail':text}
 with sqlite3.connect(DB) as db:db.execute('insert into events(ts,service,ip,kind,score,detail) values(?,?,?,?,?,?)',tuple(e.values()))
 with (DATA/'events.jsonl').open('a') as f:f.write(json.dumps(e)+'\n')
 asyncio.create_task(asyncio.to_thread(ship,e))
async def decoy(r,w,service):
 peer=w.get_extra_info('peername');ip=peer[0] if peer else 'unknown'
 try:
  if service=='ssh':
   w.write(b'SSH-2.0-OpenSSH_8.9p1 Ubuntu-3\r\n');await w.drain();await log(service,ip,await asyncio.wait_for(r.read(4096),8))
  elif service=='ftp':
   w.write(b'220 FTP ready\r\n');await w.drain()
   for _ in range(5):
    line=await asyncio.wait_for(r.readline(),12)
    if not line:break
    await log(service,ip,line);w.write(b'331 Password required\r\n' if line.upper().startswith(b'USER') else b'530 Login incorrect\r\n');await w.drain()
  elif service=='rdp':
   await log(service,ip,await asyncio.wait_for(r.read(4096),8));w.write(bytes.fromhex('0300000b06d00000123400'));await w.drain()
  else:
   raw=await asyncio.wait_for(r.read(4096),8);await log(service,ip,raw)
   body=b'<h2>Administration</h2><form method="POST"><input name="username"><input name="password" type="password"><button>Sign in</button></form>'
   w.write(b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nConnection: close\r\nContent-Length: '+str(len(body)).encode()+b'\r\n\r\n'+body);await w.drain()
 except (OSError,asyncio.TimeoutError,ConnectionError):pass
 finally:w.close()
async def dashboard(r,w):
 try:
  raw=await asyncio.wait_for(r.read(4096),5);request=raw.decode('latin1');path=request.split(' ')[1] if ' ' in request else '/'
  match=re.search(r'(?im)^authorization:\s*Bearer\s+([^\r\n]+)',request)
  if not TOKEN or not match or not hmac.compare_digest(TOKEN,match.group(1).strip()):status='401 Unauthorized';typ='text/plain';body=b'Bearer token required.'
  else:
   with sqlite3.connect(DB) as db:
    db.row_factory=sqlite3.Row;rows=[dict(x) for x in db.execute('select * from events order by id desc limit 200')];total=db.execute('select count(*) from events').fetchone()[0]
   status='200 OK'
   if path.startswith('/api/events'):typ='application/json';body=json.dumps(rows).encode()
   elif path.startswith('/export.csv'):
    out=io.StringIO();writer=csv.DictWriter(out,fieldnames=['id','ts','service','ip','kind','score','detail']);writer.writeheader();writer.writerows(rows);typ='text/csv';body=out.getvalue().encode()
   else:
    cells=''.join('<tr>'+''.join('<td>'+html.escape(str(row[key]))+'</td>' for key in ('ts','service','ip','kind','score','detail'))+'</tr>' for row in rows)
    body=(f'<html><meta name="viewport" content="width=device-width"><meta http-equiv="refresh" content="15"><title>SentinelPot</title><style>body{{background:#111827;color:#f0f5ff;font:15px system-ui;padding:24px}}td,th{{border-bottom:1px solid #456;padding:8px;text-align:left;overflow-wrap:anywhere}}table{{width:100%;border-collapse:collapse}}a{{color:#8cf}}</style><h1>SentinelPot</h1><p>{total} events | {len(set(x["ip"] for x in rows))} recent unique IPs</p><p><a href="/api/events">JSON</a> | <a href="/export.csv">CSV</a></p><table><tr><th>UTC</th><th>Service</th><th>IP</th><th>Kind</th><th>Score</th><th>Input</th></tr>{cells}</table></html>').encode();typ='text/html'
  w.write(f'HTTP/1.1 {status}\r\nContent-Type: {typ}\r\nCache-Control: no-store\r\nX-Content-Type-Options: nosniff\r\nContent-Length: {len(body)}\r\nConnection: close\r\n\r\n'.encode()+body);await w.drain()
 except (OSError,asyncio.TimeoutError):pass
 finally:w.close()
async def main():
 servers=[]
 for name,port in [('ssh',2222),('ftp',2121),('http',8080),('rdp',33890)]:servers.append(await asyncio.start_server(lambda r,w,s=name:decoy(r,w,s),'0.0.0.0',port))
 servers.append(await asyncio.start_server(dashboard,'127.0.0.1',9090))
 print('SentinelPot listening',flush=True)
 await asyncio.gather(*(s.serve_forever() for s in servers))
if __name__=='__main__':asyncio.run(main())
