"""Live GraphRAG chatbot in the browser (for the presentation demo).

    python chatbot/web_app.py            ->  http://127.0.0.1:8530

Uses the same chatbot as the notebook (graphrag.py): question -> LLM writes Cypher -> Neo4j -> grounded answer.
Neo4j connection from environment variables or a local .env.local file; LLM backend from LLM_BACKEND
(default: ollama, local qwen3:8b). Only listens on localhost.
"""
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "chatbot"))

env_file = ROOT / ".env.local"
if env_file.exists():
    for line in env_file.read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

from graphrag import GraphRAGChatbot, connect, provenance  # noqa: E402

BOT = GraphRAGChatbot(connect(), backend=os.environ.get("LLM_BACKEND", "ollama"), max_retries=1)
LOCK = threading.Lock()

PAGE = r"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Little Prince GraphRAG</title>
<style>
:root{--navy:#1F2A44;--red:#D7263D;--blue:#4C8BF5;--muted:#6b7280;--bg:#f6f7fb;--card:#fff;--line:#e5e7eb;--yellow:#F6D36B}
*{box-sizing:border-box}body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;background:var(--bg);color:var(--navy)}
header{background:#141B33;color:#fff;padding:18px 24px;display:flex;align-items:center;gap:14px}
header .star{color:var(--yellow);font-size:26px}header h1{font-size:20px;margin:0}header p{margin:2px 0 0;color:#c9cfe0;font-size:13px}
main{max-width:980px;margin:0 auto;padding:18px 16px 140px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:4px 0 16px}
.chip{border:1px solid var(--line);background:#fff;border-radius:999px;padding:7px 12px;font-size:13px;cursor:pointer;color:var(--navy)}
.chip:hover{border-color:var(--blue)}
.msg{margin:14px 0}.q{display:flex;justify-content:flex-end}.q div{background:var(--blue);color:#fff;padding:10px 14px;border-radius:14px 14px 2px 14px;max-width:80%;font-size:15px}
.a{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px;box-shadow:0 1px 2px rgba(0,0,0,.04)}
.answer{font-size:16px;line-height:1.5;margin:0 0 10px}
.badge{display:inline-block;font-size:12px;font-weight:700;padding:4px 10px;border-radius:999px;margin-right:8px}
.explicit{background:#e8f0fe;color:#1a56db}.inferred{background:#fde8eb;color:var(--red)}.mixed{background:#fff4d6;color:#8a5a00}.none{background:#f1f2f4;color:var(--muted)}
.meta{color:var(--muted);font-size:12px}
details{margin-top:10px}summary{cursor:pointer;color:var(--muted);font-size:13px}
pre{background:#0f172a;color:#e2e8f0;padding:10px 12px;border-radius:8px;overflow:auto;font-size:12.5px;white-space:pre-wrap}
pre.err{background:#fff1f2;color:#9f1239}
table{border-collapse:collapse;font-size:12.5px;margin-top:6px;width:100%}td,th{border:1px solid var(--line);padding:4px 6px;text-align:left;vertical-align:top}th{background:#f8fafc}
form{position:fixed;left:0;right:0;bottom:0;background:#fff;border-top:1px solid var(--line);padding:12px 16px}
.bar{max-width:980px;margin:0 auto;display:flex;gap:10px}
input{flex:1;font-size:16px;padding:12px 14px;border:1px solid var(--line);border-radius:10px;outline:none}input:focus{border-color:var(--blue)}
button{background:var(--navy);color:#fff;border:0;border-radius:10px;padding:0 20px;font-size:15px;cursor:pointer}button:disabled{opacity:.5}
.thinking{color:var(--muted);font-style:italic}
.timer{font-variant-numeric:tabular-nums;font-weight:700;color:var(--navy);font-style:normal}
.steps{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px}.step{background:#f1f5f9;border-radius:8px;padding:4px 8px;font-size:12px;color:var(--navy)}
.total{background:var(--navy);color:#fff}
</style></head><body>
<header><span class="star">★</span><div><h1>The Little Prince — GraphRAG chatbot</h1>
<p>Question → LLM writes Cypher (Text2Cypher) → Neo4j → grounded answer · every answer says whether it is written in the book or inferred by rule R1</p></div></header>
<main>
<div class="chips" id="chips"></div>
<div id="log"></div>
</main>
<form id="f"><div class="bar"><input id="q" placeholder="Ask about the Little Prince graph, e.g. Did the Little Prince meet the King?" autocomplete="off"><button id="b">Ask</button></div></form>
<script>
const EXAMPLES=["Did the Little Prince meet the King?","Did the Little Prince meet the Fox?","Which planets did the Little Prince visit, in order?",
"Who is the Lamplighter and what is special about his planet?","How is Silvia Hamilton Reinhardt connected to the Little Prince?","Who lives on Earth?"];
const chips=document.getElementById('chips'),log=document.getElementById('log'),q=document.getElementById('q'),b=document.getElementById('b');
EXAMPLES.forEach(t=>{const c=document.createElement('button');c.type='button';c.className='chip';c.textContent=t;c.onclick=()=>ask(t);chips.appendChild(c)});
const esc=s=>String(s).replace(/[&<>]/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[m]));
const LABEL={explicit:'Written in the book',inferred:'Inferred by rule R1',mixed:'Book + rule R1',none:'No rows in the graph'};
function table(rows){if(!rows.length)return '<p class="meta">(no rows)</p>';const k=Object.keys(rows[0]);
 return '<table><tr>'+k.map(x=>'<th>'+esc(x)+'</th>').join('')+'</tr>'+rows.map(r=>'<tr>'+k.map(x=>'<td>'+esc(JSON.stringify(r[x]))+'</td>').join('')+'</tr>').join('')+'</table>'}
async function ask(text){text=(text||q.value).trim();if(!text)return;q.value='';b.disabled=true;
 log.insertAdjacentHTML('beforeend','<div class="msg q"><div>'+esc(text)+'</div></div>');
 const box=document.createElement('div');box.className='msg a';box.innerHTML='<p class="thinking">Writing a Cypher query and asking the graph… <span class="timer">0.0 s</span></p>';log.appendChild(box);box.scrollIntoView({behavior:'smooth'});
 const t0=performance.now();const tick=setInterval(()=>{const el=box.querySelector('.timer');if(el)el.textContent=((performance.now()-t0)/1000).toFixed(1)+' s'},100);
 try{const r=await fetch('/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:text})});const d=await r.json();
  if(d.error){box.innerHTML='<pre class="err">'+esc(d.error)+'</pre>';return}
  const lines=d.answer.split('\n');const src=lines.filter(l=>l.startsWith('Source:')).join(' ');const ans=lines.filter(l=>!l.startsWith('Source:')).join('<br>');
  let att=d.attempts.map((a,i)=>'<p class="meta">Attempt '+(i+1)+(a.error?' — rejected by Neo4j':'')+'</p><pre>'+esc(a.cypher)+'</pre>'+(a.error?'<pre class="err">'+esc(a.error)+'</pre>':'')).join('');
  const T=d.timings||{};const total=((performance.now()-t0)/1000).toFixed(1);
  const steps='<div class="steps"><span class="step total">⏱ '+total+' s total</span><span class="step">1 · LLM writes Cypher: '+(T.text2cypher??'-')+' s</span><span class="step">2 · Neo4j query: '+(T.neo4j??'-')+' s</span><span class="step">3 · LLM writes answer: '+(T.answer??'-')+' s</span></div>';
  const L=d.linking||{};let link='';(L.linked||[]).forEach(x=>{link+='<span class="step">🔗 '+esc(x[0])+' → '+esc(x[1])+' ('+x[2]+')</span>'});
  (L.ambiguous||[]).forEach(x=>{link+='<span class="step">❓ '+esc(x[0])+': '+x[1].map(c=>esc(c[0])+' '+c[1]).join(' · ')+'</span>'});
  if(link)link='<div class="steps">'+link+'</div>';
  if(!d.attempts.length){box.innerHTML='<p class="answer">'+ans+'</p>'+link+'<span class="badge mixed">Clarification · entity linking</span><span class="meta">no query was run · '+((performance.now()-t0)/1000).toFixed(1)+' s</span>';return}
  box.innerHTML='<p class="answer">'+ans+'</p>'+link+'<span class="badge '+d.provenance+'">'+LABEL[d.provenance]+'</span><span class="meta">'+esc(src.replace('Source: ',''))+'</span>'+steps
   +'<details open><summary>Cypher written by the LLM</summary>'+att+'</details><details><summary>Raw result from Neo4j ('+d.result.length+' rows)</summary>'+table(d.result)+'</details>';
 }catch(e){box.innerHTML='<pre class="err">'+esc(e)+'</pre>'}finally{clearInterval(tick);b.disabled=false;q.focus()}}
document.getElementById('f').onsubmit=e=>{e.preventDefault();ask()};q.focus();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, PAGE, "text/html; charset=utf-8")
        else:
            self._send(404, "not found", "text/plain")

    def do_POST(self):
        if self.path != "/ask":
            return self._send(404, "not found", "text/plain")
        try:
            question = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}").get("question", "")
            if not question.strip():
                raise ValueError("Empty question")
            t0 = time.time()
            with LOCK:  # one question at a time: the local model handles one request well
                turn = BOT.ask(question.strip())
            out = {"question": turn.question, "answer": turn.answer, "cypher": turn.cypher,
                   "attempts": [{"cypher": c, "error": e} for c, e in turn.attempts],
                   "result": turn.result, "provenance": provenance(turn.result) if turn.cypher else "none",
                   "seconds": round(time.time() - t0, 1),
                   "timings": {k: round(v, 1) for k, v in turn.timings.items()},
                   "linking": turn.linking}
        except Exception as e:  # show the problem in the page instead of failing silently
            out = {"error": f"{type(e).__name__}: {e}"}
        self._send(200, json.dumps(out, default=str, ensure_ascii=False), "application/json; charset=utf-8")

    def log_message(self, fmt, *args):
        sys.stderr.write("%s\n" % (fmt % args))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8530"))
    print(f"Little Prince GraphRAG chatbot on http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
