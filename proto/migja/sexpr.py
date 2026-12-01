"""Minimal S-expression reader/printer for Migja (Phase 0 prototype).

Atoms are returned as `Sym` (names, keywords, operators, dotted access) or Python
str/int/float/bool for literals. Lists are Python lists.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Sym:
    name: str

    def __repr__(self) -> str:
        return self.name


class ParseError(ValueError):
    def __init__(self, msg: str, offset: int):
        super().__init__(f"{msg} at offset {offset}")
        self.offset = offset


_TOKEN = re.compile(r'\s+|;[^\n]*|\(|\)|"(?:[^"\\]|\\.)*"|[^\s()";]+')
_INT = re.compile(r"-?\d+$")
_FLOAT = re.compile(r"-?\d+\.\d+$")


_ESCAPES = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}


def _unescape(body: str) -> str:
    out, i = [], 0
    while i < len(body):
        ch = body[i]
        if ch == "\\" and i + 1 < len(body):
            out.append(_ESCAPES.get(body[i + 1], body[i + 1]))
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _atom(text: str):
    if text.startswith('"'):
        return _unescape(text[1:-1])
    if _INT.match(text):
        return int(text)
    if _FLOAT.match(text):
        return float(text)
    if text == "true":
        return True
    if text == "false":
        return False
    return Sym(text)


def parse_all(src: str) -> list:
    """Parse a sequence of top-level forms."""
    stack: list[list] = [[]]
    starts: list[int] = []
    pos = 0
    while pos < len(src):
        m = _TOKEN.match(src, pos)
        if not m:
            raise ParseError("unexpected character", pos)
        tok = m.group(0)
        if tok == "(":
            stack.append([])
            starts.append(pos)
        elif tok == ")":
            if len(stack) == 1:
                raise ParseError("unbalanced ')'", pos)
            done = stack.pop()
            starts.pop()
            stack[-1].append(done)
        elif not tok[0].isspace() and tok[0] != ";":
            stack[-1].append(_atom(tok))
        pos = m.end()
    if len(stack) != 1:
        raise ParseError("unclosed '('", starts[-1])
    return stack[0]


def dump(form) -> str:
    """Print a form in canonical one-line form."""
    if isinstance(form, list):
        return "(" + " ".join(dump(x) for x in form) + ")"
    if isinstance(form, Sym):
        return form.name
    if isinstance(form, bool):
        return "true" if form else "false"
    if isinstance(form, str):
        return '"' + form.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t") + '"'
    return repr(form)


def to_json_ast(form):
    """Encode a form as plain JSON arrays/strings (used only to compare token cost)."""
    if isinstance(form, list):
        return [to_json_ast(x) for x in form]
    if isinstance(form, Sym):
        return form.name
    if isinstance(form, str):
        return {"s": form}
    return form
