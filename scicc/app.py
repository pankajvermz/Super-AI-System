import asyncio
import os
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime, timezone

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

VERSION = "2.0.0"
HOST = os.getenv("SCICC_HOST", "127.0.0.1")
PORT = int(os.getenv("SCICC_PORT", "8000"))
DB_PATH = os.getenv("SCICC_DB_PATH", "scicc_live.db")
POLL_SECONDS = max(30, int(os.getenv("POLL_INTERVAL_SECONDS", "60")))
CG_BASE = os.getenv("COINGECKO_BASE_URL", "https://api.coingecko.com/api/v3").rstrip("/")
CG_KEY = os.getenv("COINGECKO_API_KEY", "").strip()
FX_URL = os.getenv("FX_API_URL", "https://open.er-api.com/v6/latest/USD")
ORIGINS = [x.strip() for x in os.getenv("SCICC_CORS_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000").split(",") if x.strip()]

ASSETS = [
 {"id":"bitcoin","symbol":"BTC","name":"Bitcoin","chain":"Bitcoin","sector":"L1","pq_status":"Research / proposals"},
 {"id":"ethereum","symbol":"ETH","name":"Ethereum","chain":"Ethereum","sector":"L1","pq_status":"Research / roadmap"},
 {"id":"solana","symbol":"SOL","name":"Solana","chain":"Solana","sector":"L1","pq_status":"Research / proposals"},
 {"id":"chainlink","symbol":"LINK","name":"Chainlink","chain":"Ethereum","sector":"Infrastructure","pq_status":"N/A"},
 {"id":"aave","symbol":"AAVE","name":"Aave","chain":"Ethereum","sector":"DeFi","pq_status":"N/A"},
 {"id":"arbitrum","symbol":"ARB","name":"Arbitrum","chain":"Arbitrum","sector":"L2","pq_status":"Roadmap"},
 {"id":"near","symbol":"NEAR","name":"NEAR Protocol","chain":"NEAR","sector":"L1","pq_status":"Research"},
 {"id":"algorand","symbol":"ALGO","name":"Algorand","chain":"Algorand","sector":"L1","pq_status":"Research / State Proofs"},
 {"id":"starknet","symbol":"STRK","name":"Starknet","chain":"Starknet","sector":"L2","pq_status":"STARK-based"},
 {"id":"horizen","symbol":"ZEN","name":"Horizen","chain":"Horizen","sector":"Privacy / Sidechain","pq_status":"Verify migration"},
 {"id":"quantum-resistant-ledger","symbol":"QRL","name":"Quantum Resistant Ledger","chain":"QRL","sector":"Post-Quantum","pq_status":"XMSS hash-based"},
 {"id":"abelian","symbol":"ABEL","name":"Abelian","chain":"Abelian","sector":"Post-Quantum","pq_status":"Lattice / PQ claims; verify"},
 {"id":"nervos-network","symbol":"CKB","name":"Nervos Network","chain":"Nervos","sector":"L1","pq_status":"Research"},
 {"id":"qanplatform","symbol":"QANX","name":"QANplatform","chain":"Multi-chain","sector":"Post-Quantum","pq_status":"Claims require verification"},
]
STATE = {"rows": [], "usd_inr": None, "updated_at": None, "last_error": None, "fx_source": None}
poller = None

def connect_db():
    conn = sqlite3.connect(DB_PATH, timeout=20)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect_db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS snapshots (
          id INTEGER PRIMARY KEY AUTOINCREMENT, coin_id TEXT NOT NULL, symbol TEXT NOT NULL,
          price_usd REAL, price_inr REAL, market_cap_usd REAL, volume_24h_usd REAL,
          recorded_at TEXT NOT NULL)""")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_snapshots_coin ON snapshots(coin_id,id DESC)")

def api_headers():
    h = {"accept":"application/json", "user-agent":"SCICC-Crypto-Intelligence/2.0"}
    if CG_KEY:
        h["x-cg-demo-api-key"] = CG_KEY
    return h

async def get_fx(client):
    try:
        r = await client.get(FX_URL)
        r.raise_for_status()
        rate = r.json().get("rates",{}).get("INR")
        if isinstance(rate,(int,float)) and rate > 0:
            return float(rate), FX_URL
    except (httpx.HTTPError, ValueError, TypeError):
        pass
    return STATE["usd_inr"], STATE["fx_source"]

async def poll_once():
    now = datetime.now(timezone.utc).isoformat()
    ids = ",".join(x["id"] for x in ASSETS)
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            fx, fx_source = await get_fx(client)
            r = await client.get(f"{CG_BASE}/coins/markets", headers=api_headers(),
                params={"vs_currency":"usd","ids":ids,"order":"market_cap_desc",
                "per_page":len(ASSETS),"page":1,"sparkline":"false",
                "price_change_percentage":"24h,7d"})
            r.raise_for_status()
            market = r.json()
        by_id = {x["id"]:x for x in market if isinstance(x,dict) and x.get("id")}
        rows = []
        for meta in ASSETS:
            item = by_id.get(meta["id"])
            if not item:
                continue
            usd = item.get("current_price")
            inr = round(float(usd)*fx,4) if isinstance(usd,(int,float)) and fx else None
            updated = item.get("last_updated")
            age = None
            if updated:
                try:
                    age = max(0,int(datetime.now(timezone.utc).timestamp()-datetime.fromisoformat(updated.replace("Z","+00:00")).timestamp()))
                except ValueError:
                    pass
            rows.append({**meta,"name":item.get("name") or meta["name"],"price_usd":usd,"price_inr":inr,
                "usd_inr_rate":fx,"change_24h_pct":item.get("price_change_percentage_24h"),
                "change_7d_pct":item.get("price_change_percentage_7d_in_currency"),
                "market_cap_usd":item.get("market_cap"),"fdv_usd":item.get("fully_diluted_valuation"),
                "volume_24h_usd":item.get("total_volume"),"circulating_supply":item.get("circulating_supply"),
                "total_supply":item.get("total_supply"),"max_supply":item.get("max_supply"),
                "ath_usd":item.get("ath"),"ath_change_pct":item.get("ath_change_percentage"),
                "last_updated":updated,"data_age_seconds":age,"source":"CoinGecko markets"})
        rows.sort(key=lambda x:x.get("market_cap_usd") or -1,reverse=True)
        with connect_db() as conn:
            conn.executemany("""INSERT INTO snapshots
              (coin_id,symbol,price_usd,price_inr,market_cap_usd,volume_24h_usd,recorded_at)
              VALUES (?,?,?,?,?,?,?)""",
              [(x["id"],x["symbol"],x["price_usd"],x["price_inr"],x["market_cap_usd"],x["volume_24h_usd"],now) for x in rows])
        STATE.update(rows=rows,usd_inr=fx,fx_source=fx_source,updated_at=now,last_error=None)
    except Exception as exc:
        STATE["last_error"] = f"{type(exc).__name__}: {exc}"

async def poll_loop():
    while True:
        await poll_once()
        await asyncio.sleep(POLL_SECONDS)

@asynccontextmanager
async def lifespan(app):
    global poller
    init_db()
    await poll_once()
    poller = asyncio.create_task(poll_loop())
    yield
    if poller:
        poller.cancel()
        try:
            await poller
        except asyncio.CancelledError:
            pass

app = FastAPI(title="SCICC Live Crypto Intelligence",version=VERSION,lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=ORIGINS,allow_credentials=False,
                   allow_methods=["GET","POST"],allow_headers=["*"])

@app.get("/api/health")
async def health():
    return {"status":"ok" if STATE["rows"] else "degraded","version":VERSION,
      "assets_cached":len(STATE["rows"]),"updated_at":STATE["updated_at"],
      "poll_interval_seconds":POLL_SECONDS,"usd_inr":STATE["usd_inr"],"last_error":STATE["last_error"]}

@app.post("/api/screener/refresh")
async def refresh():
    await poll_once()
    return await health()

@app.get("/api/screener")
async def screener(q:str|None=None,sector:str|None=None,
  sort:str=Query("market_cap_usd",pattern="^(market_cap_usd|volume_24h_usd|change_24h_pct|change_7d_pct)$")):
    rows=STATE["rows"]
    if q:
        term=q.strip().lower()
        rows=[x for x in rows if term in x["symbol"].lower() or term in x["name"].lower() or term in x["id"].lower()]
    if sector and sector.lower()!="all":
        rows=[x for x in rows if x["sector"].lower()==sector.strip().lower()]
    rows=sorted(rows,key=lambda x:x.get(sort) if isinstance(x.get(sort),(int,float)) else float("-inf"),reverse=True)
    return {"count":len(rows),"assets":rows,"usd_inr":STATE["usd_inr"],"updated_at":STATE["updated_at"],"last_error":STATE["last_error"]}

@app.get("/api/search")
async def search_coins(q:str=Query(...,min_length=2,max_length=80)):
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            r=await client.get(f"{CG_BASE}/search",headers=api_headers(),params={"query":q})
            r.raise_for_status()
            data=r.json()
        return {"query":q,"coins":[{"id":c.get("id"),"name":c.get("name"),"symbol":c.get("symbol"),
          "market_cap_rank":c.get("market_cap_rank"),"thumb":c.get("thumb")} for c in data.get("coins",[])[:30]]}
    except httpx.HTTPError as exc:
        raise HTTPException(502,f"CoinGecko search unavailable: {exc}") from exc

@app.get("/api/coin/{coin_id}")
async def coin_detail(coin_id:str):
    if len(coin_id)>100 or not coin_id or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789-_" for c in coin_id.lower()):
        raise HTTPException(400,"Invalid CoinGecko coin ID")
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            r=await client.get(f"{CG_BASE}/coins/{coin_id}",headers=api_headers(),
              params={"localization":"false","tickers":"false","market_data":"true","community_data":"true","developer_data":"true","sparkline":"false"})
            r.raise_for_status()
            d=r.json()
        md=d.get("market_data") or {}
        keys=["current_price","market_cap","fully_diluted_valuation","total_volume","circulating_supply",
          "total_supply","max_supply","ath","ath_date","ath_change_percentage","price_change_percentage_24h",
          "price_change_percentage_7d","price_change_percentage_30d"]
        return {"id":d.get("id"),"name":d.get("name"),"symbol":d.get("symbol"),
          "description":(d.get("description") or {}).get("en","")[:4000],"categories":d.get("categories",[]),
          "links":d.get("links",{}),"market_data":{k:md.get(k) for k in keys},
          "developer_data":d.get("developer_data"),"community_data":d.get("community_data"),
          "genesis_date":d.get("genesis_date"),"last_updated":d.get("last_updated"),"source":"CoinGecko"}
    except httpx.HTTPError as exc:
        raise HTTPException(502,f"CoinGecko detail unavailable: {exc}") from exc

@app.get("/api/screener/{coin_id}/history")
async def history(coin_id:str,limit:int=Query(100,ge=1,le=500)):
    with connect_db() as conn:
        rows=conn.execute("SELECT price_usd,price_inr,market_cap_usd,volume_24h_usd,recorded_at FROM snapshots WHERE coin_id=? ORDER BY id DESC LIMIT ?",(coin_id,limit)).fetchall()
    return {"coin_id":coin_id,"points":[dict(x) for x in reversed(rows)]}

@app.get("/",response_class=HTMLResponse)
async def dashboard():
    return HTMLResponse(DASHBOARD)

DASHBOARD = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SCICC Live Crypto Screener</title><style>
:root{color-scheme:dark}*{box-sizing:border-box}body{margin:0;background:#090d14;color:#e6edf3;font:14px system-ui;padding:20px}
main{max-width:1400px;margin:auto}.top{display:flex;gap:14px;justify-content:space-between;align-items:center;flex-wrap:wrap}
h1{font-size:22px;margin:0}.muted,.foot{color:#9ba3b4;font-size:12px}.controls{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0}
input,select,button{background:#161b22;color:#fff;border:1px solid #30363d;border-radius:8px;padding:10px}button{cursor:pointer}.primary{background:#10b981;color:#06120d;font-weight:700}
.box,.panel{background:#0d1117;border:1px solid #21262d;border-radius:12px;overflow:auto}table{width:100%;border-collapse:collapse;min-width:900px}
th,td{text-align:left;padding:11px;border-bottom:1px solid #202630;white-space:nowrap}th{color:#9ba3b4;background:#161b22;position:sticky;top:0}
tr.asset{cursor:pointer}tr.asset:hover{background:#141c28}.pos{color:#34d399}.neg{color:#fb7185}.warn{color:#fbbf24;margin:10px 0}
.panel{display:none;margin-top:16px;padding:16px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:10px}
.tile{background:#141b26;padding:12px;border-radius:8px;overflow-wrap:anywhere}.foot{margin-top:14px}
</style></head><body><main><div class="top"><div><h1>SCICC Live Crypto Screener</h1><div class="muted" id="meta">Connecting…</div></div><div><b>USD/INR:</b> <span id="fx">—</span></div></div>
<div class="controls"><input id="q" placeholder="Search symbol or name…"><select id="sector"><option>All</option><option>L1</option><option>L2</option><option>DeFi</option><option>Infrastructure</option><option>Post-Quantum</option><option>Privacy / Sidechain</option></select>
<select id="sort"><option value="market_cap_usd">Market cap</option><option value="volume_24h_usd">24h volume</option><option value="change_24h_pct">24h change</option><option value="change_7d_pct">7d change</option></select><button class="primary" id="refresh">Sync now</button></div>
<div id="warn" class="warn"></div><div class="box"><table><thead><tr><th>Asset</th><th>Chain / Sector</th><th>Price USD</th><th>Price INR</th><th>24h</th><th>7d</th><th>Market cap</th><th>24h volume</th><th>Age</th></tr></thead><tbody id="rows"><tr><td colspan="9">Loading…</td></tr></tbody></table></div>
<section id="detail" class="panel"><div class="top"><h2 id="detailTitle">Asset details</h2><button id="close">Close</button></div><div class="grid" id="detailGrid"></div></section>
<p class="foot">Research only. Market data may be delayed or incomplete. No trades are executed. A listing is not a safety review or investment recommendation.</p></main>
<script>
const $=id=>document.getElementById(id);
const money=(v,c='USD')=>typeof v==='number'?new Intl.NumberFormat('en-US',{style:'currency',currency:c,maximumFractionDigits:v<1?6:2}).format(v):'—';
const compact=v=>typeof v==='number'?new Intl.NumberFormat('en-US',{notation:'compact',maximumFractionDigits:2}).format(v):'—';
const pct=v=>typeof v==='number'?v.toFixed(2)+'%':'—';
const esc=s=>String(s??'').replace(/[&<>\"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;',\"'\":'&#39;'}[c]));
async function load(){const p=new URLSearchParams();if($('q').value.trim())p.set('q',$('q').value.trim());if($('sector').value!=='All')p.set('sector',$('sector').value);p.set('sort',$('sort').value);
try{const r=await fetch('/api/screener?'+p);const d=await r.json();if(!r.ok)throw Error(d.detail||'Feed error');
$('fx').textContent=d.usd_inr?'₹'+Number(d.usd_inr).toFixed(2):'—';$('meta').textContent='Updated: '+(d.updated_at||'waiting')+' · '+d.count+' assets · refresh every 60s';$('warn').textContent=d.last_error||'';
$('rows').innerHTML=d.assets.length?d.assets.map(x=>{const cls=v=>typeof v==='number'?(v>=0?'pos':'neg'):'';
return '<tr class="asset" data-id="'+esc(x.id)+'"><td><b>'+esc(x.symbol.toUpperCase())+'</b> · '+esc(x.name)+'</td><td>'+esc(x.chain)+' / '+esc(x.sector)+'</td><td>'+money(x.price_usd)+'</td><td>'+money(x.price_inr,'INR')+'</td><td class="'+cls(x.change_24h_pct)+'">'+pct(x.change_24h_pct)+'</td><td class="'+cls(x.change_7d_pct)+'">'+pct(x.change_7d_pct)+'</td><td>'+compact(x.market_cap_usd)+'</td><td>'+compact(x.volume_24h_usd)+'</td><td>'+(x.data_age_seconds==null?'—':x.data_age_seconds+'s')+'</td></tr>'}).join(''):'<tr><td colspan="9">No matching assets</td></tr>';
document.querySelectorAll('tr.asset').forEach(tr=>tr.addEventListener('click',()=>details(tr.dataset.id)));
}catch(e){$('warn').textContent=e.message}}
async function details(id){$('detail').style.display='block';$('detailTitle').textContent=id.toUpperCase()+' · data inspection';$('detailGrid').textContent='Loading…';
try{const [a,h]=await Promise.all([fetch('/api/coin/'+encodeURIComponent(id)).then(r=>r.json()),fetch('/api/screener/'+encodeURIComponent(id)+'/history').then(r=>r.json())]);const md=a.market_data||{};
const entries=[['Description',a.description||'Not supplied'],['Market cap',JSON.stringify(md.market_cap||{})],['FDV',JSON.stringify(md.fully_diluted_valuation||{})],['24h volume',JSON.stringify(md.total_volume||{})],['Circulating supply',JSON.stringify(md.circulating_supply)],['Total / max supply',(md.total_supply??'—')+' / '+(md.max_supply??'—')],['All-time high',JSON.stringify(md.ath||{})],['Developer data',JSON.stringify(a.developer_data||{})],['Community data',JSON.stringify(a.community_data||{})],['Stored snapshots',h.points.length],['Last updated',a.last_updated||'—']];
$('detailGrid').innerHTML=entries.map(([k,v])=>'<div class="tile"><b>'+esc(k)+'</b><p>'+esc(String(v).slice(0,1200))+'</p></div>').join('')+'<div class="tile"><b>Forensic limitation</b><p>Market fields do not prove liquidity locks, contract safety, audit validity, or absence of insider control. A separate evidence-based forensic module is required.</p></div>';
}catch(e){$('detailGrid').textContent='Unable to load detail: '+e.message}}
$('refresh').onclick=async()=>{$('refresh').disabled=true;try{await fetch('/api/screener/refresh',{method:'POST'});await load()}finally{$('refresh').disabled=false}};
$('q').addEventListener('input',load);$('sector').onchange=load;$('sort').onchange=load;$('close').onclick=()=>$('detail').style.display='none';load();setInterval(load,60000);
</script></body></html>"""

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app",host=HOST,port=PORT,reload=False)
