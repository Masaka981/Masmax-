"""Minimal S-expression reader/writer for KiCad files (strings keep quotes)."""
import re

_TOK = re.compile(r'\s*(?:(\()|(\))|("(?:[^"\\]|\\.)*")|([^\s()"]+))', re.S)


def parse(text):
    stack, cur = [], []
    pos = 0
    n = len(text)
    while pos < n:
        m = _TOK.match(text, pos)
        if not m:
            if text[pos:].strip() == "":
                break
            raise ValueError("bad sexpr at %d" % pos)
        pos = m.end()
        if m.group(1):
            stack.append(cur)
            cur = []
        elif m.group(2):
            done = cur
            cur = stack.pop()
            cur.append(done)
        else:
            cur.append(m.group(3) or m.group(4))
    return cur[0] if len(cur) == 1 else cur


def dump(e, ind=0):
    if not isinstance(e, list):
        return e
    if all(not isinstance(x, list) for x in e):
        return "(" + " ".join(e) + ")"
    parts = []
    line = "("
    first = True
    for x in e:
        if isinstance(x, list):
            parts.append(line)
            line = ""
            parts.append("\n" + "  " * (ind + 1) + dump(x, ind + 1))
        else:
            line += ("" if first else " ") + x
        first = False
    parts.append(line + ")")
    return "".join(parts)


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def uq(s):
    return s[1:-1] if s.startswith('"') else s


def find(e, key):
    return [x for x in e if isinstance(x, list) and x and x[0] == key]
