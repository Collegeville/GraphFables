#!/usr/bin/env python3
"""The GraphFables checker: python3 -I tools/check.py < jobs.json > puzzles.json

Nothing in a puzzle is trusted until it is checked here. For every draw from tools/templates.py:

1. The right answer is worked out again, independently, with sympy, from the drawn values alone:
   a shift by testing which shifted copy of the base graph matches, a domain with
   continuous_domain, an inverse with solve, a turning point from the derivative, end behavior
   from limits, and so on. The template's own answer must match it.
2. Each wrong choice must be wrong: its value differs from the right one.
3. No two choices may be equal, in words or in value.

A draw that fails any check is thrown away and drawn again with the next seed. The counts of
rejected draws, by reason, come back with the puzzles.

Input:  {"seed": "...", "slots": [{"template": "tr-shift-h", "label": "w0-1"}, ...]}
Output: {"puzzles": [...], "rejected": {"tr-shift-h": {"reason": count}}}
Slots are made in order, and no two puzzles anywhere in one run may be alike.
"""
import itertools
import json
import os
import random
import sys
from fractions import Fraction as F

import sympy as sp
from sympy.calculus.util import continuous_domain

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import templates as T  # noqa: E402

ATTEMPTS = 200
x = sp.Symbol('x', real=True)
y = sp.Symbol('y', real=True)
R = sp.Rational

# The base graphs, written out again here (same order as the templates' lists).
BASES = [lambda e: e ** 2, lambda e: sp.Abs(e), lambda e: sp.sqrt(e), lambda e: e ** 3]
REFLECT = [lambda e: sp.sqrt(e), lambda e: 2 ** e, lambda e: (e - 1) ** 2, lambda e: e ** 3 + 1, lambda e: 3 ** e]
FCOMP = [lambda c: x ** 2 + c, lambda c: 2 * x + c, lambda c: 3 * x + c]
# Points on both sides of every kink and turn the templates can draw (shifts are at most 6).
SAMPLES = [R(-17, 2), R(-5, 3), R(1, 3), R(9, 2), R(15), R(22), R(37, 2)]


def agree(g, h, points):
    """g and h take the same real value at every sample point where g is real."""
    used = 0
    for p in points:
        gv = g.subs(x, p)
        if not gv.is_real:
            continue
        hv = h.subs(x, p)
        if not hv.is_real or abs(sp.N(gv - hv, 40)) > sp.Float('1e-30'):
            return False
        used += 1
    return used >= 3


def shift_of(f, g):
    """The (horizontal, vertical) shift taking the graph of f to the graph of g, found by trying them."""
    for c in range(-10, 11):
        for d in range(-10, 11):
            if agree(g, f(x - c) + d, SAMPLES):
                return c, d
    raise ValueError('no shift matches')


def describe(c, d):
    if c and not d:
        return f'right {c}' if c > 0 else f'left {-c}'
    if d and not c:
        return f'up {d}' if d > 0 else f'down {-d}'
    raise ValueError('not a single shift')


def domain(expr):
    return continuous_domain(expr, x, sp.S.Reals)


def ends(expr):
    """End behavior as the templates word it, from the limits at ±∞."""
    left, right = sp.limit(expr, x, -sp.oo), sp.limit(expr, x, sp.oo)
    words = {(sp.oo, sp.oo): 'Up on both ends', (-sp.oo, -sp.oo): 'Down on both ends',
             (-sp.oo, sp.oo): 'Down on the left, up on the right', (sp.oo, -sp.oo): 'Up on the left, down on the right'}
    return words[(left, right)]


def inverse(expr, pick=None):
    sols = sp.solve(sp.Eq(y, expr), x)
    if pick:
        sols = [s for s in sols if pick(s)]
    assert len(sols) == 1, sols
    return sols[0].subs(y, x)


def truth(key, p):
    if key in ('tr-shift-h', 'tr-shift-v'):
        f = BASES[p['base']]
        g = f(x - p['h']) + p['k']
        return describe(*shift_of(f, g))
    if key == 'tr-reflect':
        f = REFLECT[p['base']]
        g = f(-x) if p['where'] == 'inside' else -f(x)
        pts = [R(-7, 2), R(-2), R(-1, 2), R(1, 2), R(2), R(7, 2)]
        across_y, across_x = agree(g, f(-x), pts), agree(g, -f(x), pts)
        assert across_y != across_x
        return 'Across the y-axis' if across_y else 'Across the x-axis'
    if key in ('tr-point-stretch', 'tr-point-shift', 'tr-order'):
        # g(x) = m·f(k·x + h) + n passes through (X, m·b + n) where k·X + h = a.
        X = sp.Symbol('X')
        sol = sp.solve(sp.Eq(p['in_k'] * X + p['in_h'], p['a']), X)
        return (sol[0], p['out_m'] * p['b'] + p['out_n'])
    if key == 'tr-vertex':
        g = p['m'] * (x - p['h']) ** 2 + p['k']
        [xv] = sp.solve(sp.diff(g, x), x)
        kind = 'lowest' if sp.diff(g, x, 2) > 0 else 'highest'
        return (kind, xv, g.subs(x, xv))
    if key == 'fn-domain-sqrt':
        inner = (p['a'] - x) if p['flip'] else (x - p['a'])
        return domain(sp.sqrt(inner))
    if key == 'fn-domain-fraction':
        a = p['a']
        expr = 1 / (x - a) if p['kind'] == 'simple' else (x + p['c']) / (x ** 2 - a * a)
        return domain(expr)
    if key == 'fn-evaluate':
        return (x ** 2 + p['c']).subs(x, -p['k'])
    if key == 'fn-inverse-linear':
        return inverse(p['a'] * x + p['b'])
    if key == 'fn-inverse-quadratic':
        h, k = p['h'], p['k']
        # f is used only for x ≥ h, so its inverse's outputs are ≥ h.
        return inverse((x - h) ** 2 + k, pick=lambda s: s.subs(y, k + 4) >= h)
    if key == 'fn-composition':
        f, g = FCOMP[p['f']](p['c']), x + p['d']
        return f.subs(x, g).subs(x, p['t'])
    if key == 'ex-step':
        c, b, d = p['c'], p['b'], p['d']
        return ('times', sp.simplify((c * b ** (x + d)) / (c * b ** x)))
    if key == 'ex-doubling':
        return sp.Integer(p['m']) ** R(p['t'], p['p'])
    if key == 'ex-percent':
        g = R(100 - p['rate'], 100) if p['down'] else R(100 + p['rate'], 100)
        return g ** p['k']
    if key == 'ex-same-base':
        b, m, k = sp.Integer(p['b']), p['m'], p['k']
        return {'product': b ** m * b ** k, 'power': (b ** m) ** k, 'quotient': b ** m / b ** k}[p['op']]
    if key == 'ex-half-life':
        return R(1, 2) ** R(p['t'], p['T'])
    if key == 'lg-value':
        return sp.simplify(sp.log(p['N']) / sp.log(p['b']))
    if key == 'lg-rules':
        A, B = sp.symbols(' '.join(p['letters']), positive=True)
        e = {'product': sp.log(A * B), 'quotient': sp.log(A / B), 'power': sp.log(A ** p['k'])}[p['rule']]
        return sp.expand_log(e)
    if key == 'lg-solve':
        return sp.solve(sp.Eq(sp.log(x) / sp.log(p['b']), p['k']), x)[0]
    if key == 'lg-extraneous':
        b, m, k = p['b'], p['m'], p['k']
        cands = sp.solve(sp.Eq(x * (x - k), b ** m), x)
        # log x and log(x − k) are real only for x > k.
        return frozenset(c for c in cands if c > 0 and c - k > 0)
    if key == 'lg-exp-solve':
        return sp.solve(sp.Eq(sp.Integer(p['b']) ** x, p['N']), x)[0]
    if key == 'pl-roots':
        return frozenset(sp.solve((x - p['a']) * (x + p['b']), x))
    if key == 'pl-intercept':
        return (p['c'] * (x - p['a']) * (x + p['b'])).subs(x, 0)
    if key == 'pl-end':
        return ends(p['c'] * x ** p['deg'] + p['p'] * x ** (p['deg'] - 1) + p['q'])
    if key == 'pl-multiplicity':
        a, e = p['a'], p['e']
        g = (x - a) ** e * (x - p['b'])
        assert g.subs(x, a) == 0
        left, right = g.subs(x, a - R(1, 100)), g.subs(x, a + R(1, 100))
        if left * right > 0:
            return 'It touches the axis and turns back'
        if sp.diff(g, x).subs(x, a) == 0:
            return 'It crosses the axis, flattening out as it does'
        return 'It crosses the axis'
    if key == 'pl-constant':
        poly = sp.expand(p['c'] * sp.Mul(*[(x - r) for r in p['roots']]))
        return poly.subs(x, 0)
    if key == 'rt-slope':
        return sp.Line(sp.Point(*p['p1']), sp.Point(*p['p2'])).slope
    if key == 'rt-linear':
        f = p['m'] * x + p['c']
        a, b = p['a'], p['b']
        return (f.subs(x, b) - f.subs(x, a)) / (b - a)
    if key == 'rt-quadratic':
        f = p['c'] * x ** 2 + p['d']
        a, b = p['a'], p['b']
        return (f.subs(x, b) - f.subs(x, a)) / (b - a)
    if key == 'rt-exponential':
        f = sp.Integer(p['base']) ** x
        a, b = p['a'], p['b']
        return (f.subs(x, b) - f.subs(x, a)) / (b - a)
    if key == 'cap-inverse-shifted':
        return inverse(sp.Integer(p['b']) ** (x - p['h']) + p['k'])
    if key == 'cap-half-lives':
        k = 0
        while R(1, 2) ** k >= R(1, p['N']):
            k += 1
        return k
    if key == 'cap-domain-composition':
        a = p['a']
        f, g = (lambda e: sp.sqrt(e)), (lambda e: e - a)
        return domain(f(g(x)) if p['order'] == 'fg' else g(f(x)))
    if key == 'cap-parabola-min':
        g = sp.expand((x - p['a']) * (x - p['b']))
        [xv] = sp.solve(sp.diff(g, x), x)
        return g.subs(x, xv)
    if key == 'cap-rate-ratio':
        f, k, s = sp.Integer(p['base']) ** x, p['k'], p['s']
        first = (f.subs(x, s + k) - f.subs(x, s)) / k
        second = (f.subs(x, s + 2 * k) - f.subs(x, s + k)) / k
        return sp.simplify(second / first)
    raise KeyError(f'no independent check for {key}')


# ---------------------------------------------------------------- comparisons

def same(a, b):
    """Two answers are equal: numbers, sympy expressions, sets, intervals, points or text."""
    if isinstance(a, tuple) or isinstance(b, tuple):
        return isinstance(a, tuple) and isinstance(b, tuple) and len(a) == len(b) and all(same(p, q) for p, q in zip(a, b))
    if isinstance(a, (set, frozenset)) or isinstance(b, (set, frozenset)):
        return isinstance(a, (set, frozenset)) and isinstance(b, (set, frozenset)) and set(map(sp.nsimplify, a)) == set(map(sp.nsimplify, b))
    if isinstance(a, str) or isinstance(b, str):
        return a == b
    if isinstance(a, sp.Set) or isinstance(b, sp.Set):
        return isinstance(a, sp.Set) and isinstance(b, sp.Set) and a.symmetric_difference(b) == sp.S.EmptySet
    a, b = sp.sympify(a), sp.sympify(b)
    if a.is_Rational and b.is_Rational:
        return a == b
    d = a - b
    if d == 0:
        return True
    return sp.simplify(sp.expand_log(d, force=True)) == 0


def problems(key, d):
    """Every reason this draw can't be used, or none."""
    out = []
    t = truth(key, d['params'])
    label, value = d['right']
    if not same(value, t):
        out.append('right answer disagrees with the check')
    if len(d['wrongs']) != 3:
        out.append('needs three wrong choices')
    for wl, wv, why in d['wrongs']:
        if same(wv, t):
            out.append('a wrong choice is actually right')
        if not why:
            out.append('a wrong choice names no mistake')
    labels = [label] + [w[0] for w in d['wrongs']]
    if len(set(labels)) != 4:
        out.append('two choices read the same')
    values = [value] + [w[1] for w in d['wrongs']]
    for i, j in itertools.combinations(range(4), 2):
        if same(values[i], values[j]):
            out.append('two choices are equal')
    return sorted(set(out))


# ---------------------------------------------------------------- making puzzles

def make(seed, slot, seen, rejected):
    key = slot['template']
    concept, level, maker = T.TEMPLATES[key]
    for attempt in range(ATTEMPTS):
        r = random.Random(f'{seed}:{slot["label"]}:{attempt}')
        try:
            d = maker(r)
        except T.Skip as e:
            reason = f'no clear puzzle ({e})'
        else:
            bad = problems(key, d)
            if not bad:
                order = r.sample(range(4), 4)
                options = [d['right']] + [(wl, wv) for wl, wv, _ in d['wrongs']]
                choices = [options[i][0] for i in order]
                fingerprint = json.dumps([d['prompt'], sorted(choices)])
                if fingerprint not in seen:
                    seen.add(fingerprint)
                    why = {wl: m for wl, _, m in d['wrongs']}
                    # A choice that has its own colon is quoted, so its mistake still reads clearly.
                    notes = ' '.join(f'{"“" + c + "”" if ":" in c else c}: {why[c]}' for c in choices if c != d['right'][0])
                    return {
                        'template': key, 'concept': concept, 'level': level,
                        'title': d['title'], 'prompt': d['prompt'], 'choices': choices, 'answer': choices.index(d['right'][0]),
                        'explanation': f'{d["reason"]} {notes}', 'moral': d['moral'],
                        'steps': d['steps'], 'seed': f'{seed}:{slot["label"]}:{attempt}',
                    }
                reason = 'the same as an earlier puzzle'
            else:
                reason = '; '.join(bad)
        rejected.setdefault(key, {})
        rejected[key][reason] = rejected[key].get(reason, 0) + 1
    raise SystemExit(f'{key} ({slot["label"]}): no puzzle passed the checks in {ATTEMPTS} draws: {rejected.get(key)}')


def main():
    req = json.load(sys.stdin)
    seen, rejected = set(), {}
    puzzles = [make(req['seed'], s, seen, rejected) for s in req['slots']]
    json.dump({'puzzles': puzzles, 'rejected': rejected}, sys.stdout, ensure_ascii=False)


if __name__ == '__main__':
    main()
