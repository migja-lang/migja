"""Minimal GBNF reader and Earley recognizer, to test grammars/migja.gbnf without llama.cpp.

Supports the subset the Migja grammar uses: string literals, character classes
(with ranges, negation and escapes), rule references, grouping, alternation and the
repetitions * + ? {m,n}. Matching is character-level, like llama.cpp.
"""

from __future__ import annotations

import pathlib

# A grammar is {rule_name: [alternative, ...]}; an alternative is a list of symbols.
# A symbol is ("lit", ch) | ("cls", negated, [(lo, hi), ...]) | ("ref", name).


class GrammarError(ValueError):
    pass


_ESC = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "]": "]", "[": "[", "-": "-", "/": "/"}


class _Reader:
    def __init__(self, text: str):
        self.s, self.i = text, 0
        self.rules: dict[str, list[list]] = {}
        self.n_aux = 0

    def peek(self):
        return self.s[self.i] if self.i < len(self.s) else ""

    def skip(self, newlines=True):
        while self.i < len(self.s):
            c = self.s[self.i]
            if c == "#":
                while self.i < len(self.s) and self.s[self.i] != "\n":
                    self.i += 1
            elif c in " \t" or (newlines and c in "\r\n"):
                self.i += 1
            else:
                break

    def name(self):
        j = self.i
        while self.i < len(self.s) and (self.s[self.i].isalnum() or self.s[self.i] in "-_"):
            self.i += 1
        if j == self.i:
            raise GrammarError(f"expected a rule name at {self.i}")
        return self.s[j:self.i]

    def char(self):
        c = self.s[self.i]
        self.i += 1
        if c == "\\":
            e = self.s[self.i]
            self.i += 1
            return _ESC.get(e, e)
        return c

    def aux(self, alts):
        self.n_aux += 1
        name = f"_aux{self.n_aux}"
        self.rules[name] = alts
        return ("ref", name)

    def parse(self):
        while True:
            self.skip()
            if self.i >= len(self.s):
                break
            name = self.name()
            self.skip()
            if not self.s.startswith("::=", self.i):
                raise GrammarError(f"expected ::= after {name}")
            self.i += 3
            self.rules[name] = self.alternatives(top=True)
        if "root" not in self.rules:
            raise GrammarError("grammar has no root rule")
        for alts in self.rules.values():
            for alt in alts:
                for sym in alt:
                    if sym[0] == "ref" and sym[1] not in self.rules:
                        raise GrammarError(f"undefined rule {sym[1]}")
        return self.rules

    def alternatives(self, top=False):
        alts = [self.sequence(top)]
        while True:
            self.skip(newlines=not top)
            if self.peek() == "|":
                self.i += 1
                alts.append(self.sequence(top))
            else:
                return alts

    def sequence(self, top):
        seq = []
        while True:
            self.skip(newlines=not top)
            # at top level a rule ends at a newline that starts the next "name ::="
            if top and self.peek() in ("\n", "\r"):
                j = self.i
                self.skip()
                save = self.i
                try:
                    self.name()
                    self.skip(newlines=False)
                    is_rule = self.s.startswith("::=", self.i)
                except GrammarError:
                    is_rule = False
                self.i = save
                if is_rule or self.i >= len(self.s):
                    return seq
                if self.peek() == "|":
                    return seq
                continue
            c = self.peek()
            if c == "" or c in "|)":
                return seq
            if c == '"':
                self.i += 1
                items = []
                while self.peek() != '"':
                    items.append(("lit", self.char()))
                self.i += 1
                atom = items
            elif c == "[":
                self.i += 1
                neg = self.peek() == "^"
                if neg:
                    self.i += 1
                ranges = []
                while self.peek() != "]":
                    lo = self.char()
                    hi = lo
                    if self.peek() == "-" and self.s[self.i + 1] != "]":
                        self.i += 1
                        hi = self.char()
                    ranges.append((lo, hi))
                self.i += 1
                atom = [("cls", neg, ranges)]
            elif c == "(":
                self.i += 1
                alts = self.alternatives()
                self.skip()
                if self.peek() != ")":
                    raise GrammarError(f"unclosed group at {self.i}")
                self.i += 1
                atom = [self.aux(alts)]
            else:
                atom = [("ref", self.name())]
            seq.extend(self.repeat(atom))

    def repeat(self, atom):
        c = self.peek()
        if c == "*":
            self.i += 1
            ref = self.aux([])
            self.rules[ref[1]] = [[], atom + [ref]]
            return [ref]
        if c == "+":
            self.i += 1
            ref = self.aux([])
            self.rules[ref[1]] = [atom, atom + [ref]]
            return [ref]
        if c == "?":
            self.i += 1
            return [self.aux([[], atom])]
        if c == "{":
            j = self.s.index("}", self.i)
            body = self.s[self.i + 1:j]
            self.i = j + 1
            lo, _, hi = body.partition(",")
            lo, hi = int(lo), int(hi) if hi else int(lo)
            return [self.aux([atom * k for k in range(lo, hi + 1)])]
        return atom


def load(path: str | pathlib.Path) -> dict:
    return _Reader(pathlib.Path(path).read_text(encoding="utf-8")).parse()


def _match(sym, ch) -> bool:
    if sym[0] == "lit":
        return sym[1] == ch
    inside = any(lo <= ch <= hi for lo, hi in sym[2])
    return inside != sym[1]


def accepts(rules: dict, text: str, start: str = "root") -> bool:
    """Earley recognizer over characters."""
    n = len(text)
    chart = [dict() for _ in range(n + 1)]  # item -> None ; item = (rule, alt_index, dot, origin)

    def add(i, item, queue):
        if item not in chart[i]:
            chart[i][item] = None
            queue.append(item)

    def alt(item):
        return rules[item[0]][item[1]]

    q0: list = []
    for k in range(len(rules[start])):
        add(0, (start, k, 0, 0), q0)
    for i in range(n + 1):
        queue = q0 if i == 0 else list(chart[i])
        completed_empty: set = set()
        j = 0
        while j < len(queue):
            item = queue[j]
            j += 1
            rule, ai, dot, origin = item
            seq = alt(item)
            if dot == len(seq):  # complete
                if origin == i:
                    completed_empty.add(rule)
                for parent in list(chart[origin]):
                    pseq = alt(parent)
                    if parent[2] < len(pseq) and pseq[parent[2]] == ("ref", rule):
                        add(i, (parent[0], parent[1], parent[2] + 1, parent[3]), queue)
                continue
            sym = seq[dot]
            if sym[0] == "ref":  # predict
                for k in range(len(rules[sym[1]])):
                    add(i, (sym[1], k, 0, i), queue)
                if sym[1] in completed_empty:
                    add(i, (rule, ai, dot + 1, origin), queue)
            elif i < n and _match(sym, text[i]):  # scan
                chart[i + 1][(rule, ai, dot + 1, origin)] = None
        if i < n and not chart[i + 1]:
            return False
    return any(it[0] == start and it[3] == 0 and it[2] == len(alt(it)) for it in chart[n])
