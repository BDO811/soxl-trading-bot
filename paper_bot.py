"""Local paper-trading prototype. No brokerage orders are sent."""
import sqlite3, os, json, time
from decimal import Decimal, ROUND_HALF_UP
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs
DB = Path(os.environ.get('SOXL_PAPER_DB', Path(__file__).with_name('state.sqlite3')))
STARTED = time.time()
SHARES = 1000
def connect():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def cents(p):
 d=Decimal(str(p));
 if not d.is_finite() or d<=0: raise ValueError('Invalid price')
 return int((d*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
def init():
 with connect() as c:
  c.executescript("""
   CREATE TABLE IF NOT EXISTS cycles(
    id INTEGER PRIMARY KEY, buy INTEGER, sell INTEGER,
    state TEXT, bought INTEGER, sold INTEGER
   );
   CREATE UNIQUE INDEX IF NOT EXISTS one_active ON cycles((1)) WHERE state != 'complete';
   CREATE TABLE IF NOT EXISTS settings(
    id INTEGER PRIMARY KEY CHECK(id=1), running INTEGER, quote INTEGER
   );
   INSERT OR IGNORE INTO settings VALUES(1,0,NULL);
  """)
  c.execute('BEGIN IMMEDIATE')
  columns = {column['name'] for column in c.execute('PRAGMA table_info(cycles)')}
  for column in ('buy_qty', 'sell_qty', 'buy_value', 'sell_value', 'completed_at'):
   if column not in columns:
    c.execute(f'ALTER TABLE cycles ADD COLUMN {column} INTEGER')
  c.execute("""
   UPDATE cycles SET buy_qty = COALESCE(buy_qty, CASE WHEN bought IS NULL THEN 0 ELSE 1000 END),
    sell_qty = COALESCE(sell_qty, CASE WHEN sold IS NULL THEN 0 ELSE 1000 END),
    buy_value = COALESCE(buy_value, 1000 * bought, 0),
    sell_value = COALESCE(sell_value, 1000 * sold, 0)
   WHERE buy_qty IS NULL OR sell_qty IS NULL
  """)

def tick(price, available=SHARES):
 p = cents(price)
 if p <= 10 or type(available) is not int or not 0 <= available <= SHARES:
  raise ValueError('Invalid quote or simulated fill quantity')
 with connect() as c:
  c.execute('BEGIN IMMEDIATE')
  c.execute('UPDATE settings SET quote=? WHERE id=1', (p,))
  if c.execute('SELECT running FROM settings').fetchone()[0] != 1:
   return
  row = c.execute("SELECT * FROM cycles WHERE state != 'complete'").fetchone()
  if row and row['state'] == 'waiting_buy' and p <= row['buy'] and available:
   fill = min(available, SHARES - row['buy_qty'])
   qty = row['buy_qty'] + fill
   value = row['buy_value'] + fill * p
   state = 'waiting_sell' if qty == SHARES else 'waiting_buy'
   c.execute('UPDATE cycles SET buy_qty=?, buy_value=?, bought=?, state=? WHERE id=?',
             (qty, value, value / qty, state, row['id']))
  elif row and row['state'] == 'waiting_sell' and p >= row['sell'] and available:
   fill = min(available, SHARES - row['sell_qty'])
   qty = row['sell_qty'] + fill
   value = row['sell_value'] + fill * p
   complete = qty == SHARES
   c.execute('UPDATE cycles SET sell_qty=?, sell_value=?, sold=?, state=?, completed_at=? WHERE id=?',
             (qty, value, value / qty, 'complete' if complete else 'waiting_sell',
              int(time.time()) if complete else None, row['id']))
   if complete:
    row = None
  if row is None:
   c.execute("""
    INSERT INTO cycles(buy,sell,state,buy_qty,sell_qty,buy_value,sell_value)
    VALUES(?,?,'waiting_buy',0,0,0,0)
   """, (p - 10, p + 90))

def status():
 with connect() as c:
  c.execute('BEGIN')
  totals = c.execute("""
   SELECT COUNT(*), COALESCE(SUM(sell_value-buy_value),0),
    COALESCE(SUM(CASE WHEN completed_at >= strftime('%s','now','start of day') + 0
                 THEN sell_value-buy_value END),0),
    COALESCE(SUM(CASE WHEN completed_at >= strftime('%s','now','start of month') + 0
                 THEN sell_value-buy_value END),0)
   FROM cycles WHERE state='complete'
  """).fetchone()
  return {
   'settings': dict(c.execute('SELECT * FROM settings').fetchone()),
   'cycles': [dict(row) for row in c.execute('SELECT * FROM cycles ORDER BY id DESC LIMIT 100')],
   'completed_cycles': totals[0], 'gross_profit_cents': totals[1],
   'daily_gross_profit_cents': totals[2], 'monthly_gross_profit_cents': totals[3],
   'uptime_seconds': int(time.time() - STARTED), 'heartbeat': int(time.time()),
   'fidelity_connection': 'Disconnected',
  }

HTML='''<!doctype html><meta charset=utf-8><title>SOXL Bot | Paper mode</title><style>body{font:16px system-ui;background:#f2f5f8;color:#17283b;max-width:900px;margin:40px auto;padding:20px}section{background:white;padding:24px;border-radius:12px;margin:16px 0}button,input{padding:10px;margin:5px}pre{white-space:pre-wrap}small{color:#526477}</style><h1>SOXL Bot</h1><p>Athem Ventures / PAPER SIMULATION ONLY</p><section>1,000 shares · Buy −$0.10 · Sell +$1.00 · GTC<br><small>Manual simulated quotes. No Fidelity connection or real executions.</small><p><button onclick="send('start')">Start</button><button onclick="send('pause')">Pause</button><button onclick="send('stop')">Stop</button><input id="price" type="number" step="0.01" min="0.11" placeholder="Simulated quote"><button onclick="send('quote',document.getElementById('price').value)">Feed quote</button><label>Shares available <input id="size" type="number" step="1" min="0" max="1000" value="1000"></label></p></section><section id="status"></section><script>const money=n=>n==null?'—':'$'+(n/100).toFixed(2);async function refresh(){let s=await (await fetch('/status')).json();document.getElementById('status').innerHTML='<h2>'+ (({1:'Running',0:'Paused',[-1]:'Stopped'})[s.settings.running])+'</h2>Quote: '+money(s.settings.quote)+'<p>Simulated gross profit: '+money(s.gross_profit_cents)+'<br>Today (UTC): '+money(s.daily_gross_profit_cents)+' | This month (UTC): '+money(s.monthly_gross_profit_cents)+'<br>Completed cycles: '+s.completed_cycles+' | Uptime: '+s.uptime_seconds+'s<br>Last heartbeat: '+new Date(s.heartbeat*1000).toLocaleString()+' | Fidelity: '+s.fidelity_connection+'</p><h3>Cycles</h3>'+s.cycles.map(c=>`<p>#${c.id} | ${c.state} | Buy ${money(c.buy)} (${c.buy_qty}/1000) | Sell ${money(c.sell)} (${c.sell_qty}/1000) | Filled buy ${money(c.bought)} | Filled sell ${money(c.sold)}</p>`).join('')}async function send(action,price=''){let r=await fetch('/control',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,price,available:document.getElementById('size').valueAsNumber})});if(!r.ok)alert(await r.text());refresh()}refresh();setInterval(refresh,3000)</script>'''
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
   n=int(self.headers.get('Content-Length','0')); 
   if not 0 < n < 4096: raise ValueError('Invalid request size')
   d=json.loads(self.rfile.read(n)); a=d['action']
   if a=='quote': tick(d['price'], d.get('available', SHARES))
   elif a in ('start','pause','stop'):
    with connect() as c: c.execute('UPDATE settings SET running=? WHERE id=1',({'start': 1, 'pause': 0, 'stop': -1}[a],))
   else: raise ValueError('Unknown action')
   self.reply(200,'{}')
  except (ValueError, ArithmeticError, KeyError, TypeError): self.reply(400,'Invalid request')
if __name__=='__main__':
 init(); print('Paper dashboard: http://127.0.0.1:8765',flush=True); ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
