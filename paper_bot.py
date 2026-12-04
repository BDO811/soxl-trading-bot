"""Local paper-trading prototype. No brokerage orders are sent."""
import sqlite3, os, json, time, threading
from decimal import Decimal, ROUND_HALF_UP
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs
DB=Path(__file__).with_name('state.sqlite3')
def connect():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def cents(p):
 d=Decimal(str(p));
 if not d.is_finite() or d<=0: raise ValueError('Invalid price')
 return int((d*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
def init():
 with connect() as c:
  c.executescript('CREATE TABLE IF NOT EXISTS cycles(id INTEGER PRIMARY KEY, buy INTEGER, sell INTEGER, state TEXT, bought INTEGER, sold INTEGER); CREATE UNIQUE INDEX IF NOT EXISTS one_active ON cycles((1)) WHERE state != "complete"; CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY CHECK(id=1), running INTEGER, quote INTEGER); INSERT OR IGNORE INTO settings VALUES(1,0,NULL);')
def tick(price):
 p=cents(price)
 if p<=10: raise ValueError('Price too low')
 with connect() as c:
  c.execute('BEGIN IMMEDIATE'); c.execute('UPDATE settings SET quote=? WHERE id=1',(p,))
  if not c.execute('SELECT running FROM settings').fetchone()[0]: return
  row=c.execute('SELECT * FROM cycles WHERE state != "complete"').fetchone()
  if row and row['state']=='waiting_buy' and p<=row['buy']:
   c.execute('UPDATE cycles SET state="waiting_sell", bought=? WHERE id=?',(p,row['id']))
  elif row and row['state']=='waiting_sell' and p>=row['sell']:
   c.execute('UPDATE cycles SET state="complete", sold=? WHERE id=?',(p,row['id'])); row=None
  if row is None: c.execute('INSERT INTO cycles(buy,sell,state) VALUES(?,?,"waiting_buy")',(p-10,p+90))
def status():
 with connect() as c:
  return {'settings':dict(c.execute('SELECT * FROM settings').fetchone()),'cycles':[dict(r) for r in c.execute('SELECT * FROM cycles ORDER BY id DESC LIMIT 100')], 'gross_profit_cents':c.execute('SELECT COALESCE(SUM((sold-bought)*1000),0) FROM cycles WHERE state="complete"').fetchone()[0]}
HTML='''<!doctype html><meta charset=utf-8><title>SOXL Bot | Paper mode</title><style>body{font:16px system-ui;background:#f2f5f8;color:#17283b;max-width:900px;margin:40px auto;padding:20px}section{background:white;padding:24px;border-radius:12px;margin:16px 0}button,input{padding:10px;margin:5px}pre{white-space:pre-wrap}small{color:#526477}</style><h1>SOXL Bot</h1><p>Athem Ventures / PAPER SIMULATION ONLY</p><section>1,000 shares · Buy −$0.10 · Sell +$1.00 · GTC<br><small>Manual simulated quotes. No Fidelity connection or real executions.</small><p><button onclick="send('start')">Start</button><button onclick="send('pause')">Pause</button><input id="price" type="number" step="0.01" min="0.11" placeholder="Simulated quote"><button onclick="send('quote',document.getElementById('price').value)">Feed quote</button></p></section><section id="status"></section><script>const money=n=>n==null?'—':'$'+(n/100).toFixed(2);async function refresh(){let s=await (await fetch('/status')).json();document.getElementById('status').innerHTML='<h2>'+ (s.settings.running?'Running':'Paused')+'</h2>Quote: '+money(s.settings.quote)+'<p>Simulated gross profit: '+money(s.gross_profit_cents)+'</p><h3>Cycles</h3>'+s.cycles.map(c=>`<p>#${c.id} | ${c.state} | Buy ${money(c.buy)} | Sell ${money(c.sell)} | Filled buy ${money(c.bought)} | Filled sell ${money(c.sold)}</p>`).join('')}async function send(action,price=''){let r=await fetch('/control',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,price})});if(!r.ok)alert(await r.text());refresh()}refresh();setInterval(refresh,3000)</script>'''
class Handler(BaseHTTPRequestHandler):
 def reply(self,code,body,typ='application/json'):
  self.send_response(code); self.send_header('Content-Type',typ); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(body.encode())
 def do_GET(self):
  if self.path=='/': self.reply(200,HTML,'text/html; charset=utf-8')
  elif self.path=='/status': self.reply(200,json.dumps(status()))
  else: self.reply(404,'Not found')
 def do_POST(self):
  try:
   if self.path!='/control' or self.headers.get('Content-Type')!='application/json' or self.headers.get('Origin') not in ('http://127.0.0.1:8765','http://localhost:8765'): return self.reply(403,'Local controls only')
   n=int(self.headers.get('Content-Length','0')); assert 0<n<4096
   d=json.loads(self.rfile.read(n)); a=d['action']
   if a=='quote': tick(d['price'])
   elif a in ('start','pause'):
    with connect() as c: c.execute('UPDATE settings SET running=? WHERE id=1',(int(a=='start'),))
   else: raise ValueError('Unknown action')
   self.reply(200,'{}')
  except Exception as e: self.reply(400,'Invalid request')
if __name__=='__main__':
 init(); print('Paper dashboard: http://127.0.0.1:8765',flush=True); ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
