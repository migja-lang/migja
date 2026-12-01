"""Local app server for `migja run`: renders routes, handles events, reloads on change.

Single user, bound to 127.0.0.1. State lives in the server; the page only sends
input values and action numbers.
"""

from __future__ import annotations

import html
import json
import pathlib
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .checker import check
from .diagnostics import Diagnostic, write_log
from .graph import Graph
from .interp import MigjaRuntimeError, Runtime
from .render import Renderer

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{title}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{{font-family:system-ui,sans-serif;margin:0;background:#f6f7f9;color:#1d2330}}
#app{{max-width:960px;margin:0 auto;padding:16px 24px}}
.col{{display:flex;flex-direction:column;gap:12px}} .col>button,.col>select,.col>input{{align-self:flex-start}} .row{{display:flex;flex-wrap:wrap;gap:8px;align-items:center}}
h1{{font-size:1.6rem;margin:8px 0}} h2{{font-size:1.15rem;margin:8px 0}} p{{margin:0}}
.bold{{font-weight:700}} .small{{color:#6b7280;font-size:.9em}}
input,select,button{{font:inherit;padding:6px 10px;border:1px solid #c9ced6;border-radius:6px;background:#fff}}
button{{background:#2563eb;color:#fff;border-color:#2563eb;cursor:pointer}} button:hover{{background:#1d4ed8}}
button.danger{{background:#dc2626;border-color:#dc2626}} button.danger:hover{{background:#b91c1c}}
table{{border-collapse:collapse;background:#fff;width:100%}} th,td{{border:1px solid #e3e6eb;padding:6px 10px;text-align:left}}
th{{background:#eef1f5}} a{{color:#2563eb;margin-right:12px}}
#msgs{{position:fixed;right:16px;bottom:16px;display:flex;flex-direction:column;gap:8px}}
.msg{{background:#1d2330;color:#fff;padding:10px 14px;border-radius:8px}} .msg.error{{background:#b91c1c}}
.banner{{background:#fef3c7;border:1px solid #f59e0b;padding:8px 12px;border-radius:6px;margin-bottom:12px;white-space:pre-wrap}}
</style></head>
<body><div id="app">{body}</div><div id="msgs"></div>
<script>
const path = location.pathname;
function toast(text, cls) {{
  const d = document.createElement('div'); d.className = 'msg ' + (cls || ''); d.textContent = text;
  document.getElementById('msgs').appendChild(d); setTimeout(() => d.remove(), 3500);
}}
// Events go to the server one at a time, in order. Every event carries the current value
// of every bound input, and values typed while a request is in flight are put back after
// the re-render, so a slow response never overwrites what the user just typed.
const valueOf = el => el.type === 'checkbox' ? el.checked : el.value;
const dirty = {{}};
let queue = Promise.resolve();
function binds() {{
  const out = {{}};
  document.querySelectorAll('[data-bind]').forEach(el => {{ out[el.dataset.bind] = valueOf(el); }});
  return out;
}}
async function post(ev) {{
  const sent = binds();
  for (const k in sent) if (dirty[k] === sent[k]) delete dirty[k];
  const r = await fetch('/_event', {{method: 'POST', headers: {{'Content-Type': 'application/json'}},
    body: JSON.stringify(Object.assign({{path, binds: sent}}, ev))}});
  const res = await r.json();
  if (res.go) {{ location.href = res.go; return; }}
  if (res.html !== undefined) {{
    const next = document.createElement('div');
    next.innerHTML = res.html;
    morphChildren(document.getElementById('app'), next);
  }}
  (res.msgs || []).forEach(m => toast(m));
  (res.errors || []).forEach(m => toast(m, 'error'));
}}
// Update the page in place instead of replacing it, so the input being typed into keeps
// its element, focus and value (replacing it would drop keystrokes).
function morph(from, to) {{
  if (from.nodeType !== to.nodeType || from.nodeName !== to.nodeName ||
      (from.dataset && to.dataset && from.dataset.bind !== to.dataset.bind)) {{
    from.replaceWith(to.cloneNode(true)); return;
  }}
  if (from.nodeType === 3) {{ if (from.nodeValue !== to.nodeValue) from.nodeValue = to.nodeValue; return; }}
  if (from.nodeType !== 1) return;
  for (const a of Array.from(from.attributes)) if (!to.hasAttribute(a.name)) from.removeAttribute(a.name);
  for (const a of Array.from(to.attributes)) if (from.getAttribute(a.name) !== a.value) from.setAttribute(a.name, a.value);
  morphChildren(from, to);
  const k = from.dataset && from.dataset.bind;
  if (k && from !== document.activeElement) {{
    if (from.type === 'checkbox') from.checked = (k in dirty) ? dirty[k] : to.hasAttribute('checked');
    else if (from.tagName === 'SELECT') {{
      const sel = to.querySelector('option[selected]');
      from.value = (k in dirty) ? dirty[k] : (sel ? sel.value : '');
    }} else from.value = (k in dirty) ? dirty[k] : to.getAttribute('value') || '';
  }}
}}
function morphChildren(from, to) {{
  const a = Array.from(from.childNodes), b = Array.from(to.childNodes);
  for (let i = 0; i < b.length; i++) {{
    if (i < a.length) morph(a[i], b[i]); else from.appendChild(b[i].cloneNode(true));
  }}
  for (let i = b.length; i < a.length; i++) a[i].remove();
}}
function send(ev) {{ queue = queue.then(() => post(ev)).catch(e => toast(String(e), 'error')); return queue; }}
document.addEventListener('input', e => {{ const el = e.target; if (el.dataset.bind) dirty[el.dataset.bind] = valueOf(el); }});
document.addEventListener('click', e => {{
  const b = e.target.closest('[data-act]'); if (b) send({{kind: 'act', act: +b.dataset.act}});
}});
document.addEventListener('change', e => {{
  const el = e.target; if (!el.dataset.bind) return;
  dirty[el.dataset.bind] = valueOf(el);
  send({{kind: 'bind', state: el.dataset.bind, value: valueOf(el)}});
}});
</script></body></html>
"""


class App:
    def __init__(self, graph_path: pathlib.Path, db_path: pathlib.Path, log_path: pathlib.Path):
        self.graph_path, self.db_path, self.log_path = graph_path, db_path, log_path
        self.lock = threading.Lock()
        self.mtime = None
        self.banner = ""
        self.rt: Runtime | None = None
        self.renderer: Renderer | None = None
        self.routes: dict[str, str] = {}
        self.reload()

    def reload(self):
        mtime = self.graph_path.stat().st_mtime
        if mtime == self.mtime:
            return
        self.mtime = mtime
        g = Graph.load(self.graph_path)
        diags, _ = check(g)
        if diags:
            write_log(diags, self.log_path)
            self.banner = "The graph on disk does not pass check; showing the last good version.\n" + "\n".join(
                d.short() for d in diags[:5])
            if self.rt is not None:
                return
            raise SystemExit("\n".join(d.short() for d in diags))
        old_state = self.rt.state if self.rt else {}
        self.rt = Runtime(g, self.db_path)
        for k, v in old_state.items():  # keep what the user typed across hot reloads
            if k in self.rt.state:
                self.rt.state[k] = v
        self.renderer = Renderer(self.rt)
        self.routes = {n.name: n.form[2].name for n in g.of("route")}
        self.banner = ""

    def render(self, path: str) -> tuple[str, list[str]]:
        errors = []
        view = self.routes.get(path)
        if view is None:
            links = "".join(f'<li><a href="{html.escape(p)}">{html.escape(p)}</a></li>' for p in self.routes)
            return f"<h1>No route for {html.escape(path)}</h1><ul>{links}</ul>", errors
        try:
            body = self.renderer.render_view(view)
        except MigjaRuntimeError as e:
            self.log_runtime(e)
            body, errors = "", [f"{e.code} {e.node_id}: {e.message}"]
        banner = f'<div class="banner">{html.escape(self.banner)}</div>' if self.banner else ""
        return banner + body, errors

    def log_runtime(self, e: MigjaRuntimeError):
        write_log([Diagnostic(e.code, e.node_id, e.message, phase="run")], self.log_path)

    def bind(self, name, v):
        rt = self.rt
        if name not in rt.state:
            return
        cur = rt.state[name]
        try:
            if isinstance(cur, bool):
                v = bool(v)
            elif isinstance(cur, int):
                v = int(float(v)) if str(v).strip() not in ("", "-") else 0
            elif isinstance(cur, float):
                v = float(v) if str(v).strip() not in ("", "-") else 0.0
        except ValueError:
            return  # keep the old value when the input is not a number
        rt.state[name] = v

    def event(self, ev: dict) -> dict:
        rt = self.rt
        rt.msgs, rt.nav = [], None
        errors = []
        for name, v in (ev.get("binds") or {}).items():
            self.bind(name, v)
        if ev.get("kind") == "bind":
            self.bind(ev.get("state"), ev.get("value"))
        elif ev.get("kind") == "act":
            i = ev.get("act")
            if isinstance(i, int) and 0 <= i < len(self.renderer.actions):
                fn, args = self.renderer.actions[i]
                ok, err = rt.run_handler(fn, args)
                if not ok:
                    self.log_runtime(err)
                    errors.append(f"{err.code} {err.node_id}: {err.message}")
        if rt.nav:
            return {"go": rt.nav}
        body, render_errors = self.render(ev.get("path", "/"))
        return {"html": body, "msgs": rt.msgs, "errors": errors + render_errors}


def make_handler(app: App):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, code, body: bytes, ctype):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?")[0]
            if path == "/favicon.ico":
                return self._send(404, b"", "text/plain")
            with app.lock:
                app.reload()
                body, errors = app.render(path)
            if errors:
                body += "".join(f'<div class="banner">{html.escape(e)}</div>' for e in errors)
            page = PAGE.format(title="Migja app", body=body)
            self._send(200, page.encode("utf-8"), "text/html; charset=utf-8")

        def do_POST(self):
            if self.path != "/_event":
                return self._send(404, b"", "text/plain")
            n = int(self.headers.get("Content-Length", "0"))
            try:
                ev = json.loads(self.rfile.read(n) or b"{}")
            except json.JSONDecodeError:
                return self._send(400, b"bad json", "text/plain")
            with app.lock:
                app.reload()
                res = app.event(ev)
            self._send(200, json.dumps(res, ensure_ascii=False).encode("utf-8"), "application/json")

    return Handler


def serve(graph_path, db_path, log_path, port: int = 8765, ready: threading.Event | None = None):
    app = App(pathlib.Path(graph_path), pathlib.Path(db_path), pathlib.Path(log_path))
    httpd = ThreadingHTTPServer(("127.0.0.1", port), make_handler(app))
    if ready is not None:
        ready.httpd = httpd
        ready.set()
    httpd.serve_forever()
