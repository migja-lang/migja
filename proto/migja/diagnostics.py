"""Structured English diagnostics with stable codes (spec: diagnostics-log)."""

from __future__ import annotations

import datetime as dt
import json
import pathlib
from dataclasses import dataclass, field

# Stable codes. Never rename one; add new ones instead.
CODES = {
    "E_SYNTAX": "Source is not well-formed S-expressions.",
    "E_BAD_NODE": "Top-level form is not a valid node.",
    "E_BAD_NAME": "Name is not a valid identifier.",
    "E_DUPLICATE_NODE": "Two nodes have the same ID.",
    "E_DUPLICATE_NAME": "A name is used by two nodes that share a namespace.",
    "E_BAD_FORM": "A form has the wrong shape or is used in the wrong place.",
    "E_BAD_TYPE": "A type expression is not valid.",
    "E_UNKNOWN_NAME": "A name is not defined in this scope.",
    "E_UNKNOWN_FIELD": "A record has no such field.",
    "E_UNKNOWN_FN": "A call refers to a function that does not exist.",
    "E_UNKNOWN_VIEW": "A view reference does not exist.",
    "E_UNKNOWN_ROUTE": "A link points to a path with no route.",
    "E_UNKNOWN_UI": "A UI form does not exist.",
    "E_DUPLICATE_ROUTE": "Two routes have the same path.",
    "E_NOT_STATE": "A state operation targets something that is not a state node.",
    "E_TYPE_MISMATCH": "A value has the wrong type.",
    "E_ARITY_MISMATCH": "A call has the wrong number of arguments.",
    "E_CAPABILITY_DENIED": "An effect is used without the capability declared.",
    "E_DB_TABLE_NOT_FOUND": "A table does not exist.",
    "E_DB_COL_NOT_FOUND": "A column does not exist in the table.",
    "E_DB_MISSING_COL": "An insert omits a required column.",
    "E_DB_NO_PK": "A table has no primary key.",
    "E_NODE_EXISTS": "A patch adds a node that already exists.",
    "E_NODE_NOT_FOUND": "A patch changes a node that does not exist.",
    "E_STALE_VER": "A patch was written against an old version of a node.",
    "E_NOT_READ": "A patch replaces a node the agent has not read in this session.",
    "E_BAD_PATCH": "A patch is not well-formed.",
    "E_VIEW_CYCLE": "Views include each other in a loop.",
    "E_RUNTIME": "An error happened while running the app.",
    "E_DB_CONSTRAINT": "The database rejected a write.",
}


@dataclass
class Diagnostic:
    code: str
    node_id: str
    message: str
    path: str = ""
    available: list = field(default_factory=list)
    repair_hint: str = ""
    phase: str = "check"
    # Typed repair plan: a fix the tool can apply without the model rewriting the node.
    #   {"kind": "rename", "path": P, "from": A, "to": B}   replace symbol A at path P with B
    #   {"kind": "add_capability", "cap": C}                 add C to the (uses ...) of the fn node
    fix: dict | None = None

    def to_dict(self) -> dict:
        d = {
            "ts": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "phase": self.phase,
            "code": self.code,
            "node_id": self.node_id,
            "path": self.path,
            "message": self.message,
        }
        if self.available:
            d["available"] = self.available
        if self.repair_hint:
            d["repair_hint"] = self.repair_hint
        if self.fix:
            d["fix"] = self.fix
        return d

    def short(self) -> str:
        where = f"{self.node_id} {self.path}".strip()
        text = f"{self.code} {where}: {self.message}"
        if self.available:
            text += f" Available: {', '.join(map(str, self.available[:12]))}."
        if self.repair_hint:
            text += f" Hint: {self.repair_hint}"
        return text


def write_log(diags: list[Diagnostic], log_path: pathlib.Path) -> None:
    if not diags:
        return
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as f:
        for d in diags:
            f.write(json.dumps(d.to_dict(), ensure_ascii=False) + "\n")
