"""Render view nodes to HTML. Button actions are stored in a registry so the
browser only sends back an action number, never code."""

from __future__ import annotations

import html

from .interp import MigjaRuntimeError, Runtime, Some, show_value
from .sexpr import Sym

MAX_DEPTH = 30


class Renderer:
    def __init__(self, rt: Runtime):
        self.rt = rt
        self.views = {n.name: n for n in rt.g.of("view")}
        self.actions: list[tuple[str, list]] = []

    def render_view(self, name: str) -> str:
        self.actions = []
        return self.ui(self.views[name].form[2], {}, 0, f"view:{name}")

    def action_button(self, label_expr, call, env, node_id, style_attr) -> str:
        args = [self.ev(x, env, node_id) for x in call[1:]]
        self.actions.append((call[0].name, args))
        label = html.escape(show_value(self.ev(label_expr, env, node_id)))
        return f'<button data-act="{len(self.actions) - 1}"{style_attr}>{label}</button>'

    def ev(self, e, env, node_id):
        self.rt.node_id = node_id
        return self.rt.eval(e, env)

    def ui(self, u, env, depth, node_id) -> str:
        if depth > MAX_DEPTH:
            raise MigjaRuntimeError("E_VIEW_CYCLE", node_id, "Views are nested too deeply.")
        h, a = u[0].name, u[1:]
        esc = html.escape
        if h in ("col", "row"):
            return f'<div class="{h}">' + "".join(self.ui(c, env, depth + 1, node_id) for c in a) + "</div>"
        if h == "text":
            text = esc(show_value(self.ev(a[0], env, node_id)))
            style = a[1].name if len(a) == 2 else None
            if style == "title":
                return f"<h1>{text}</h1>"
            if style == "section":
                return f"<h2>{text}</h2>"
            return f'<p class="{style or ""}">{text}</p>'
        if h == "button":
            style = f' class="{a[2].name}"' if len(a) == 3 else ""
            return self.action_button(a[0], a[1][1], env, node_id, style)
        if h in ("input", "number", "check"):
            s = a[0].name
            v = self.rt.state.get(s)
            if h == "check":
                return f'<label class="check"><input type="checkbox" data-bind="{s}"{" checked" if v else ""}> {esc(s)}</label>'
            kind = 'type="number" step="any" data-num="1"' if h == "number" else 'type="text"'
            return f'<input {kind} data-bind="{s}" placeholder="{esc(s)}" value="{esc(show_value(v) if v is not None else "")}">'
        if h == "select":
            s = a[0].name
            cur = self.rt.state.get(s)
            opts = ['<option value="">--</option>']
            for o in self.ev(a[1], env, node_id):
                sel = " selected" if o["value"] == cur else ""
                opts.append(f'<option value="{esc(str(o["value"]))}"{sel}>{esc(show_value(o["label"]))}</option>')
            return f'<select data-bind="{s}" data-num="{1 if isinstance(cur, (int, float)) else 0}">' + "".join(opts) + "</select>"
        if h == "grid":
            cols = [c.name for c in a[1][1:]]
            actions = a[2:]
            rows = self.ev(a[0], env, node_id)
            head = "".join(f"<th>{esc(c)}</th>" for c in cols) + "<th></th>" * len(actions)
            body = []
            for r in rows:
                cells = "".join(f"<td>{esc(show_value(r.get(c)))}</td>" for c in cols)
                for act in actions:
                    var, call = act[2][1][0].name, act[2][2]
                    cells += "<td>" + self.action_button(act[1], call, {**env, var: r}, node_id, "") + "</td>"
                body.append(f"<tr>{cells}</tr>")
            width = len(cols) + len(actions)
            empty = f'<tr><td colspan="{width}" class="small">empty</td></tr>' if not rows else ""
            return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}{empty}</tbody></table>"
        if h == "each":
            f = a[1]
            var = f[1][0].name
            out = []
            for item in self.ev(a[0], env, node_id):
                out.append(self.ui(f[2], {**env, var: item}, depth + 1, node_id))
            return "".join(out)
        if h == "when":
            v = self.ev(a[0], env, node_id)
            return self.ui(a[1], env, depth + 1, node_id) if (v.value if isinstance(v, Some) else v) else ""
        if h == "link":
            return f'<a href="{esc(a[1])}">{esc(show_value(self.ev(a[0], env, node_id)))}</a>'
        if h == "show":
            v = a[0].name
            return self.ui(self.views[v].form[2], {}, depth + 1, f"view:{v}")
        raise MigjaRuntimeError("E_RUNTIME", node_id, f"Unknown UI form '{h}'.")
