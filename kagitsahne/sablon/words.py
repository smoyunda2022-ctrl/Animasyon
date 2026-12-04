"""Word timings (absolute) + helpers for captions and system text reveal."""
import json, re
import os
from timeline import CUES, LINES, ALIAS

_P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "render", "words.json")
_W = json.load(open(_P)) if os.path.exists(_P) else {}   # align.py çalışınca dolar
WORDS = {}
for i in CUES:
    ws = _W.get(ALIAS.get(i, i))
    if ws:
        s = CUES[i][0]
        WORDS[i] = [(w, s + a, s + b) for w, a, b in ws]

def wt(i, k):
    """(t0, t1) of word k of line i"""
    _, a, b = WORDS[i][k]; return a, b

def reveal(i, t, tokens):
    """tokens: list of (display_text, word_from, word_to). Each token types out while its words are spoken.
    Tokens are joined with spaces; returns the visible string."""
    out = []
    for text, k0, k1 in tokens:
        a = WORDS[i][k0][1]; b = WORDS[i][k1][2]
        if t < a: break
        if t >= b or b - a < 0.02:
            out.append(text)
        else:
            n = max(1, int(len(text) * (t - a) / (b - a) + 0.999))
            out.append(text[:n]); break
    return " ".join(out)

def toks(i, text=None):
    """1:1 tokens from the spoken words (optionally a display text with the same word count)."""
    ws = (text or " ".join(w for w, _, _ in WORDS[i])).split()
    assert len(ws) == len(WORDS[i]), (i, ws)
    return [(w, k, k) for k, w in enumerate(ws)]

def phrase_chunks(i):
    """caption phrases: break after punctuation; tiny phrases merge forward; long ones split.
    returns [(text, show_t, hide_t)]"""
    ws = WORDS[i]
    groups, cur = [], []
    for k, (w, a, b) in enumerate(ws):
        cur.append(k)
        if re.search(r"[\.\,\?\!…:]\"?$", w): groups.append(cur); cur = []
    if cur: groups.append(cur)
    merged = []
    for g in groups:
        txt = " ".join(ws[k][0] for k in g)
        prev = " ".join(ws[k][0] for k in merged[-1]) if merged else ""
        gap = ws[g[0]][1] - ws[merged[-1][-1]][2] if merged else 0
        if merged and len(prev) < 9 and len(prev) + 1 + len(txt) <= 30 and gap < 0.3:
            merged[-1] = merged[-1] + g
        else: merged.append(g)
    # split overlong groups
    final = []
    for g in merged:
        txt = " ".join(ws[k][0] for k in g)
        if len(txt) > 44 and len(g) > 3:
            h = len(g) // 2; final += [g[:h], g[h:]]
        else: final.append(g)
    out = []
    for n, g in enumerate(final):
        show = ws[g[0]][1] - 0.12
        hide = ws[final[n + 1][0]][1] - 0.12 if n + 1 < len(final) else ws[g[-1]][2] + 0.45
        out.append((" ".join(ws[k][0] for k in g), show, hide))
    return out
