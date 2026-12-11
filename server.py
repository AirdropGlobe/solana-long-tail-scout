#!/usr/bin/env python3
"""Zero dependency web dashboard.

Run:  python3 server.py            then open http://localhost:8765
API:  GET /api/scout?q=find+5+solana+tokens&mode=live
      GET /api/scout?q=micro+cap+defi&mode=demo
"""
from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import load_dotenv  # noqa: E402
from scout.agent import ScoutAgent  # noqa: E402
from scout.coingecko import CoinGeckoError  # noqa: E402

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Solana Long Tail Scout</title>
<style>
body{font-family:system-ui,sans-serif;background:#0b1020;color:#e8ecf8;
margin:0;padding:32px 18px}
.wrap{max-width:920px;margin:0 auto}
h1{font-size:34px;margin:0 0 6px}
.sub{color:#9fb0d8;margin-bottom:22px;line-height:1.5}
.bar{display:flex;gap:10px;flex-wrap:wrap}
input{flex:1;min-width:260px;padding:13px 15px;border-radius:12px;
border:1px solid #2b3a66;background:#121a33;color:#fff;font-size:16px}
button{padding:13px 20px;border:0;border-radius:12px;background:#14f195;
color:#06281a;font-weight:700;cursor:pointer;font-size:16px}
button.ghost{background:#1c2a52;color:#dbe6ff}
.card{background:#121a33;border:1px solid #24335f;border-radius:16px;
padding:18px;margin:14px 0}
.score{float:right;background:#14f195;color:#06281a;font-weight:800;
border-radius:999px;padding:4px 12px}
.meta{color:#9fb0d8;line-height:1.6}
.flag{color:#ffb86b}
.mono{font-family:ui-monospace,monospace;font-size:12px;word-break:break-all}
footer{color:#7d8fb8;margin-top:26px;line-height:1.6}
</style></head><body><div class="wrap">
<h1>Solana Long Tail Scout</h1>
<p class="sub">An AI research agent that scans the Solana ecosystem on
CoinGecko, scores long tail tokens on liquidity, momentum, size,
drawdown and supply, then verifies every shortlisted mint on Solana
mainnet and quotes it through Jupiter. Read only. Nothing is signed.</p>
<div class="bar">
<input id="q" value="find 5 undervalued solana tokens">
<button onclick="run('live')">Scout live</button>
<button class="ghost" onclick="run('demo')">Offline demo</button>
</div>
<div id="out"></div>
<footer>Market data by CoinGecko. On chain checks via Solana RPC and
Jupiter. Research tool only, not financial advice.</footer>
</div><script>
const money=v=>v==null?'n/a':v>=1e9?'$'+(v/1e9).toFixed(2)+'B':
v>=1e6?'$'+(v/1e6).toFixed(1)+'M':v>=1e3?'$'+(v/1e3).toFixed(1)+'K':
'$'+Number(v).toFixed(4);
async function run(mode){
 const q=document.getElementById('q').value;
 const out=document.getElementById('out');
 out.innerHTML='<p class="meta">Scouting. CoinGecko scan plus Solana verification takes a few seconds.</p>';
 try{
  const r=await fetch('/api/scout?mode='+mode+'&q='+encodeURIComponent(q));
  const d=await r.json();
  if(d.error){out.innerHTML='<div class="card flag">'+d.error+'</div>';return;}
  let h='<div class="card"><b>Brief.</b> '+d.brief+
   '<p class="meta">'+d.steps.join('<br>')+'</p></div>';
  d.picks.forEach((p,i)=>{
   h+='<div class="card"><span class="score">'+p.score.toFixed(1)+'</span>'+
   '<h3>'+(i+1)+'. '+p.name+' ('+p.symbol+')</h3>'+
   '<p class="meta">Price '+money(p.price_usd)+' · Market cap '+
   money(p.market_cap_usd)+' · Volume 24h '+money(p.volume_24h_usd)+
   ' · Rank '+p.rank+'<br>Liquidity '+p.components.liquidity+
   ' · Momentum '+p.components.momentum+' · Size '+p.components.size+
   ' · Drawdown '+p.components.drawdown+' · Supply '+p.components.supply+
   '<br>Why: '+p.why+'</p>';
   if(p.solana&&p.solana.exists){
     h+='<p class="meta">Solana verified · '+p.solana.program+
     ' · decimals '+p.solana.decimals+'<br><span class="mono">'+
     p.solana.mint+'</span></p>';
   } else if(p.solana){
     h+='<p class="flag">Solana not verified. '+(p.solana.error||'')+'</p>';
   }
   if(p.jupiter&&p.jupiter.tradable){
     h+='<p class="meta">Jupiter 0.1 SOL quote ok · price impact '+
     p.jupiter.price_impact_pct.toFixed(3)+'% · route '+
     (p.jupiter.route||[]).join(' to ')+'</p>';
   }
   (p.flags||[]).forEach(f=>{h+='<p class="flag">Risk flag: '+f+'</p>';});
   h+='</div>';
  });
  out.innerHTML=h;
 }catch(e){out.innerHTML='<div class="card flag">'+e+'</div>';}
}
run('demo');
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the demo terminal clean
        pass

    def _send(self, code: int, body: bytes, content_type: str):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self._send(200, PAGE.encode("utf-8"), "text/html; charset=utf-8")
            return
        if parsed.path == "/api/scout":
            params = parse_qs(parsed.query)
            query = (params.get("q") or ["find 5 solana tokens"])[0]
            mode = (params.get("mode") or ["live"])[0]
            if mode not in {"live", "demo"}:
                mode = "live"
            try:
                report = ScoutAgent().run(query, mode=mode)
                self._send(200, json.dumps(report).encode("utf-8"),
                           "application/json")
            except CoinGeckoError as exc:
                self._send(502, json.dumps({"error": str(exc)}).encode("utf-8"),
                           "application/json")
            return
        if parsed.path == "/health":
            self._send(200, b'{"ok": true}', "application/json")
            return
        self._send(404, b"not found", "text/plain")


def main() -> int:
    load_dotenv()
    port = int(os.getenv("PORT", "8765"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"Solana Long Tail Scout at http://localhost:{port}")
    server.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
