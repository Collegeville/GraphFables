"""GraphFables puzzle templates.

Each template draws a few values from a seeded random stream and returns one multiple-choice
puzzle: the right answer, worked out by the usual rule, and three wrong choices, each the exact
result of a named, common mistake. Labels and explanations are written here in plain Unicode,
never printed by sympy. Nothing here is trusted on its own: tools/check.py works out every right
answer again with sympy, from the drawn values alone, and rejects a draw if the two disagree, if a
wrong choice is secretly right, or if two choices coincide.

A template returns a dict:
  title, prompt          what the player reads
  right                  (label, value)
  reason                 why the right answer is right (the start of the explanation)
  wrongs                 three (label, value, mistake)
  moral                  one line
  params                 the drawn values, which check.py uses to work the answer out itself
  steps                  a difficulty input: the reasoning steps
Values are numbers (int or Fraction), sympy expressions in x, sympy sets, sets of numbers,
tuples (points), or text, so that check.py can compare them with its own answer.
"""
from fractions import Fraction as F
from math import ceil, floor, log as mlog

import sympy as sp

x = sp.Symbol('x', real=True)
WORDS = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten'}
SUPS = str.maketrans('0123456789-', '⁰¹²³⁴⁵⁶⁷⁸⁹⁻')
SUBS = str.maketrans('0123456789', '₀₁₂₃₄₅₆₇₈₉')
MINUS = '−'


class Skip(Exception):
    """This draw can't make a clear puzzle; draw again."""


def need(cond, why):
    if not cond:
        raise Skip(why)


def w(n):
    return WORDS.get(n, str(n))


def sup(n):
    return str(n).translate(SUPS)


def n(v):
    """A number as text, with a true minus sign: 3, −2, 5/2, −1/3."""
    v = F(v)
    s = str(v.numerator) if v.denominator == 1 else f'{abs(v.numerator)}/{v.denominator}'
    if v.denominator != 1 and v < 0:
        s = '-' + s
    return s.replace('-', MINUS)


def dec(v, places=4):
    """A decimal that ends: 1.331. Refuses one that doesn't end within `places`."""
    v = F(v)
    scaled = v * 10 ** places
    need(scaled.denominator == 1, 'not a short decimal')
    s = f'{int(scaled) // 10 ** places}.{int(scaled) % 10 ** places:0{places}d}'.rstrip('0').rstrip('.')
    return s


def shifted(h):
    """x − 3, x + 3 or x, for (x − h)."""
    if h == 0:
        return 'x'
    return f'x {MINUS} {h}' if h > 0 else f'x + {-h}'


def plus(k):
    """' + 4', ' − 4' or '', to add a constant."""
    if k == 0:
        return ''
    return f' + {k}' if k > 0 else f' {MINUS} {-k}'


def units(v):
    return f'{abs(v)} unit' if abs(v) == 1 else f'{abs(v)} units'


def times(m, v):
    """'4 × (−3)' or '4 × 3'."""
    return f'{n(m)} × ({n(v)})' if v < 0 else f'{n(m)} × {n(v)}'


def then_add(k):
    return f'add {n(k)}' if k > 0 else f'subtract {n(-k)}'


def lg(b):
    return 'log' if b == 10 else f'log{str(b).translate(SUBS)}'


def point(p):
    return f'({n(p[0])}, {n(p[1])})'


# Base graphs for the transformation puzzles: name, how to write f(inner), and the sympy function.
BASES = [
    ('x²', lambda s: f'({s})²', lambda e: e ** 2),
    ('|x|', lambda s: f'|{s}|', lambda e: sp.Abs(e)),
    ('√x', lambda s: f'√({s})', lambda e: sp.sqrt(e)),
    ('x³', lambda s: f'({s})³', lambda e: e ** 3),
]


# ---------------------------------------------------------------- transformations

def tr_shift_h(r):
    bi = r.randrange(len(BASES))
    name, write, _ = BASES[bi]
    h = r.choice([v for v in range(-6, 7) if v])
    way, other = ('right', 'left') if h > 0 else ('left', 'right')
    sign = 'minus' if h > 0 else 'plus'
    return {
        'title': 'Which way?',
        'prompt': f'The graph of y = {write(shifted(h))} is the graph of y = {name} moved…',
        'right': (f'{units(h)} {way}', f'{way} {abs(h)}'),
        'reason': f'Every point moves to where {shifted(h)} takes the old x-value: the old x = 0 is now at x = {n(h)}, {units(h)} {way}.',
        'wrongs': [
            (f'{units(h)} {other}', f'{other} {abs(h)}', f'read the {sign} sign as the direction: inside the function, shifts go the opposite way.'),
            (f'{units(h)} up', f'up {abs(h)}', 'treated a change inside the function as a vertical shift.'),
            (f'{units(h)} down', f'down {abs(h)}', 'treated a change inside the function as a vertical shift, and down.'),
        ],
        'moral': 'Inside the function, shifts go the opposite way to the sign.',
        'params': {'base': bi, 'h': h, 'k': 0}, 'steps': 1,
    }


def tr_shift_v(r):
    bi = r.randrange(len(BASES))
    name, write, _ = BASES[bi]
    k = r.choice([v for v in range(-6, 7) if v])
    way, other = ('up', 'down') if k > 0 else ('down', 'up')
    side, oside = ('left', 'right') if k > 0 else ('right', 'left')
    return {
        'title': 'Which way?',
        'prompt': f'The graph of y = {name.replace("x", "x", 1)}{plus(k)} is the graph of y = {name} moved…',
        'right': (f'{units(k)} {way}', f'{way} {abs(k)}'),
        'reason': f'{"Adding" if k > 0 else "Subtracting"} {abs(k)} outside the function changes every y-value by {n(k)}: the whole graph moves {units(k)} {way}.',
        'wrongs': [
            (f'{units(k)} {other}', f'{other} {abs(k)}', 'moved it the wrong way: outside the function, a plus moves the graph up.' if k > 0 else 'moved it the wrong way: outside the function, a minus moves the graph down.'),
            (f'{units(k)} {side}', f'{side} {abs(k)}', 'treated a change outside the function as a sideways shift.'),
            (f'{units(k)} {oside}', f'{oside} {abs(k)}', 'treated a change outside the function as a sideways shift, the other way.'),
        ],
        'moral': 'Outside the function, shifts go the way the sign says.',
        'params': {'base': bi, 'h': 0, 'k': k}, 'steps': 1,
    }


REFLECT = [
    ('√x', '√(−x)', '−√x', lambda e: sp.sqrt(e)),
    ('2ˣ', '2⁻ˣ', '−2ˣ', lambda e: 2 ** e),
    (f'(x {MINUS} 1)²', f'(−x {MINUS} 1)²', f'−(x {MINUS} 1)²', lambda e: (e - 1) ** 2),
    ('x³ + 1', '(−x)³ + 1', '−(x³ + 1)', lambda e: e ** 3 + 1),
    ('3ˣ', '3⁻ˣ', '−3ˣ', lambda e: 3 ** e),
]


def tr_reflect(r):
    bi = r.randrange(len(REFLECT))
    name, inside, outside, _ = REFLECT[bi]
    where = r.choice(['inside', 'outside'])
    shown = inside if where == 'inside' else outside
    right, wrong = ('Across the y-axis', 'Across the x-axis') if where == 'inside' else ('Across the x-axis', 'Across the y-axis')
    return {
        'title': 'A mirror image',
        'prompt': f'The graph of y = {shown} is the graph of y = {name} reflected…',
        'right': (right, right),
        'reason': ('A minus inside the function, on x, swaps left and right: each point (a, b) goes to (−a, b), a reflection across the y-axis.'
                   if where == 'inside' else 'A minus outside the function, on y, swaps up and down: each point (a, b) goes to (a, −b), a reflection across the x-axis.'),
        'wrongs': [
            (wrong, wrong, 'mixed up the two: a minus inside flips left and right; a minus outside flips up and down.'),
            ('Across the line y = x', 'Across the line y = x', 'that\'s the inverse function, which swaps x and y.'),
            ('It isn\'t reflected; it moves 1 unit left', 'left 1', 'read the minus sign as a shift, but nothing is added or subtracted.'),
        ],
        'moral': 'A minus inside flips left and right; a minus outside flips up and down.',
        'params': {'base': bi, 'where': where}, 'steps': 1,
    }


def transform_point(r, kind):
    """Shared by the point-moving templates: (a, b) on y = f(x); where does it go?"""
    a = r.choice([v for v in range(-6, 7) if v])
    b = r.choice([v for v in range(-6, 7) if v])
    return a, b


def tr_point_stretch(r):
    a, b = transform_point(r, 'stretch')
    k = r.choice([2, 3, 4])
    where = r.choice(['inside', 'outside'])
    if where == 'inside':
        eq = f'y = f({k}x)'
        right = (F(a, k), F(b))
        wrongs = [
            (point((k * a, b)), (F(k * a), F(b)), f'multiplied the x-value by {k}: inside the function, a stretch works the opposite way, so divide.'),
            (point((a, k * b)), (F(a), F(k * b)), 'treated a change inside the function as a vertical stretch.'),
            (point((F(a, k), k * b)), (F(a, k), F(k * b)), 'stretched both ways: the y-value stays the same.'),
        ]
        reason = f'The new graph reaches f({n(a)}) = {n(b)} when {k}x = {n(a)}, that is at x = {n(F(a, k))}. So ({n(a)}, {n(b)}) moves to {point(right)}: squeezed toward the y-axis.'
    else:
        eq = f'y = {k}f(x)'
        right = (F(a), F(k * b))
        wrongs = [
            (point((F(a, k), b)), (F(a, k), F(b)), 'treated a change outside the function as a sideways squeeze.'),
            (point((k * a, b)), (F(k * a), F(b)), 'treated a change outside the function as a sideways stretch.'),
            (point((a, b + k)), (F(a), F(b + k)), f'added {k} instead of multiplying by it.'),
        ]
        reason = f'Multiplying outside the function multiplies every y-value: at x = {n(a)} the new y is {times(k, b)} = {n(k * b)}.'
    return {
        'title': 'Where does the point go?',
        'prompt': f'The point ({n(a)}, {n(b)}) is on the graph of y = f(x). Which point must be on the graph of {eq}?',
        'right': (point(right), right), 'reason': reason, 'wrongs': wrongs,
        'moral': 'Inside the function, stretches and shifts work the opposite way.',
        'params': {'a': a, 'b': b, 'in_k': k if where == 'inside' else 1, 'in_h': 0, 'out_m': k if where == 'outside' else 1, 'out_n': 0}, 'steps': 2,
    }


def tr_point_shift(r):
    a, b = transform_point(r, 'shift')
    h = r.choice([v for v in range(-5, 6) if v])
    k = r.choice([v for v in range(-5, 6) if v])
    eq = f'y = f({shifted(-h)}){plus(k)}'
    right = (F(a - h), F(b + k))
    return {
        'title': 'Where does the point go?',
        'prompt': f'The point ({n(a)}, {n(b)}) is on the graph of y = f(x). Which point must be on the graph of {eq}?',
        'right': (point(right), right),
        'reason': f'The new graph reaches f({n(a)}) when {shifted(-h)} = {n(a)}, at x = {n(a - h)}; then {then_add(k)}: ({n(a)}, {n(b)}) moves to {point(right)}.',
        'wrongs': [
            (point((a + h, b + k)), (F(a + h), F(b + k)), 'moved x the way the sign inside says: inside the function, shifts go the opposite way.'),
            (point((a - h, b - k)), (F(a - h), F(b - k)), 'moved y the wrong way: outside the function, shifts go the way the sign says.'),
            (point((a + h, b - k)), (F(a + h), F(b - k)), 'moved both the wrong way.'),
        ],
        'moral': 'Inside the function, shifts go the opposite way; outside, they go the way the sign says.',
        'params': {'a': a, 'b': b, 'in_k': 1, 'in_h': h, 'out_m': 1, 'out_n': k}, 'steps': 2,
    }


def tr_order(r):
    a, b = transform_point(r, 'order')
    m = r.choice([2, 3, 4])
    h = r.choice([v for v in range(-4, 5) if v])
    k = r.choice([v for v in range(-6, 7) if v])
    eq = f'y = {m}f({shifted(h)}){plus(k)}'
    right = (F(a + h), F(m * b + k))
    return {
        'title': 'Where does the point go?',
        'prompt': f'The point ({n(a)}, {n(b)}) is on the graph of y = f(x). Which point must be on the graph of {eq}?',
        'right': (point(right), right),
        'reason': f'Inside: {shifted(h)} = {n(a)} at x = {n(a + h)}. Outside, in order: multiply by {m}, then {then_add(k)}: {times(m, b)}{plus(k)} = {n(m * b + k)}.',
        'wrongs': [
            (point((a - h, m * b + k)), (F(a - h), F(m * b + k)), 'moved x the way the sign inside says: inside the function, shifts go the opposite way.'),
            (point((a + h, m * (b + k))), (F(a + h), F(m * (b + k))), f'added {n(k)} before multiplying by {m}, but the {m} multiplies f(x) only.'),
            (point((a + h, b + k)), (F(a + h), F(b + k)), f'forgot the stretch by {m}.'),
        ],
        'moral': 'Outside the function, follow the order of operations: stretch, then shift.',
        'params': {'a': a, 'b': b, 'in_k': 1, 'in_h': -h, 'out_m': m, 'out_n': k}, 'steps': 3,
    }


def tr_vertex(r):
    m = r.choice([-3, -2, -1, 1, 2, 3])
    h = r.choice([v for v in range(-6, 7) if v])
    k = r.choice([v for v in range(-6, 7) if v])
    lead = '' if m == 1 else ('−' if m == -1 else f'{n(m)}')
    eq = f'y = {lead}({shifted(h)})²{plus(k)}'
    kind, okind = ('lowest', 'highest') if m > 0 else ('highest', 'lowest')
    return {
        'title': 'The turning point',
        'prompt': f'What is the turning point of the graph of {eq}?',
        'right': (f'Its {kind} point is ({n(h)}, {n(k)})', (kind, F(h), F(k))),
        'reason': f'({shifted(h)})² is never negative and is 0 at x = {n(h)}, so y is {n(k)} there; {"a positive" if m > 0 else "a negative"} coefficient makes that the {kind} point.',
        'wrongs': [
            (f'Its {okind} point is ({n(h)}, {n(k)})', (okind, F(h), F(k)), 'ignored the sign in front: a negative coefficient turns the graph upside down.' if m < 0 else 'expected a turn downward, but a positive coefficient opens upward.'),
            (f'Its {kind} point is ({n(-h)}, {n(k)})', (kind, F(-h), F(k)), 'read the sign inside as the direction: inside the function, shifts go the opposite way.'),
            (f'Its {kind} point is ({n(k)}, {n(h)})', (kind, F(k), F(h)), 'swapped the two coordinates.'),
        ],
        'moral': 'In a(x − h)² + k, the turning point is (h, k), and the sign of a says which way.',
        'params': {'m': m, 'h': h, 'k': k}, 'steps': 3,
    }


# ---------------------------------------------------------------- functions

def fn_domain_sqrt(r):
    a = r.choice([v for v in range(-9, 10) if v])
    flip = r.choice([False, False, True])
    if not flip:
        inner, right, rlabel = shifted(a), sp.Interval(a, sp.oo), f'x ≥ {n(a)}'
        wrongs = [
            (f'x > {n(a)}', sp.Interval.open(a, sp.oo), f'left out x = {n(a)}, where the root is √0 = 0.'),
            (f'x ≥ {n(-a)}', sp.Interval(-a, sp.oo), f'flipped the sign of the {abs(a)}.'),
            ('All real numbers', sp.S.Reals, 'forgot that square roots of negative numbers aren\'t real.'),
        ]
        reason = f'The inside must not be negative: {inner} ≥ 0, so x ≥ {n(a)}. Zero is allowed: √0 = 0.'
    else:
        inner, right, rlabel = f'{a} {MINUS} x' if a > 0 else f'{MINUS}x {MINUS} {-a}', sp.Interval(-sp.oo, a), f'x ≤ {n(a)}'
        wrongs = [
            (f'x ≥ {n(a)}', sp.Interval(a, sp.oo), f'pointed the inequality the wrong way: {inner} ≥ 0 means x ≤ {n(a)}.'),
            (f'x < {n(a)}', sp.Interval.open(-sp.oo, a), f'left out x = {n(a)}, where the root is √0 = 0.'),
            ('All real numbers', sp.S.Reals, 'forgot that square roots of negative numbers aren\'t real.'),
        ]
        reason = f'The inside must not be negative: {inner} ≥ 0, so x ≤ {n(a)}. Zero is allowed: √0 = 0.'
    return {
        'title': 'Where is it defined?',
        'prompt': f'For real numbers, what is the domain of f(x) = √({inner})?',
        'right': (rlabel, right), 'reason': reason, 'wrongs': wrongs,
        'moral': 'A square root needs what\'s inside to be zero or more.',
        'params': {'a': a, 'flip': flip}, 'steps': 1,
    }


def fn_domain_fraction(r):
    a = r.randint(1, 9)
    kind = r.choice(['simple', 'square'])
    if kind == 'simple':
        s = r.choice([1, -1])
        a = s * a
        expr = f'1/({shifted(a)})'
        right = (f'All real numbers except {n(a)}', sp.S.Reals - sp.FiniteSet(a))
        wrongs = [
            (f'All real numbers except {n(-a)}', sp.S.Reals - sp.FiniteSet(-a), 'flipped the sign: the bottom is zero where x equals the number subtracted.'),
            (f'x > {n(a)}', sp.Interval.open(a, sp.oo), 'treated it like a square root; below that value the bottom is negative, which is fine.'),
            ('All real numbers', sp.S.Reals, 'forgot that you can\'t divide by zero.'),
        ]
        reason = f'Only a zero on the bottom is a problem: {shifted(a)} = 0 at x = {n(a)}.'
    else:
        c = r.choice([v for v in range(-9, 10) if v and abs(v) != a])
        expr = f'(x{plus(c)})/(x² {MINUS} {a * a})'
        right = (f'All real numbers except {a} and {MINUS}{a}', sp.S.Reals - sp.FiniteSet(a, -a))
        wrongs = [
            (f'All real numbers except {a}', sp.S.Reals - sp.FiniteSet(a), f'found only one root of x² = {a * a}: (−{a})² is {a * a} too.'),
            (f'All real numbers except {n(-c)}', sp.S.Reals - sp.FiniteSet(-c), 'looked at the top: a zero on top is fine; only the bottom can\'t be zero.'),
            ('All real numbers', sp.S.Reals, 'forgot that you can\'t divide by zero.'),
        ]
        reason = f'The bottom is zero when x² = {a * a}, at x = {a} and x = {MINUS}{a}. The top can be anything.'
    return {
        'title': 'Where is it defined?',
        'prompt': f'For real numbers, what is the domain of f(x) = {expr}?',
        'right': right, 'reason': reason, 'wrongs': wrongs,
        'moral': 'A fraction is defined wherever its bottom isn\'t zero.',
        'params': {'kind': kind, 'a': a, 'c': c if kind == 'square' else 0}, 'steps': 2,
    }


def fn_evaluate(r):
    c = r.choice([v for v in range(-9, 10) if v])
    k = r.randint(2, 7)
    right = k * k + c
    return {
        'title': 'Plug it in',
        'prompt': f'f(x) = x²{plus(c)}. What is f({MINUS}{k})?',
        'right': (n(right), right),
        'reason': f'Put {MINUS}{k} in place of x, brackets and all: ({MINUS}{k})² = {k * k}, and {k * k}{plus(c)} = {n(right)}.',
        'wrongs': [
            (n(-k * k + c), -k * k + c, f'squared {k} and then put the minus in front: ({MINUS}{k})² is {k * k}, not {MINUS}{k * k}.'),
            (n(-2 * k + c), -2 * k + c, 'doubled instead of squaring.'),
            (n(k * k), k * k, f'forgot the{plus(c)}.'),
        ],
        'moral': 'Put a negative input in brackets before you square it.',
        'params': {'c': c, 'k': k}, 'steps': 1,
    }


def fn_inverse_linear(r):
    a = r.randint(2, 6)
    b = r.choice([v for v in range(-9, 10) if v])
    f = f'{a}x{plus(b)}'
    right = (x - b) / a
    return {
        'title': 'Undo it',
        'prompt': f'f(x) = {f}. What is the inverse function f⁻¹(x)?',
        'right': (f'({shifted(b)})/{a}', right),
        'reason': f'Undo the steps in reverse: {"subtract" if b > 0 else "add"} {abs(b)}, then divide by {a}. Check: f(({shifted(b)})/{a}) = x.',
        'wrongs': [
            (f'1/({f})', 1 / (a * x + b), 'took the reciprocal: f⁻¹ means the inverse function, not 1/f.'),
            (f'({shifted(-b)})/{a}', (x + b) / a, f'undid the multiplication but {"added" if b > 0 else "subtracted"} {abs(b)} again instead of undoing it.'),
            (f'{a}x{plus(-b)}', a * x - b, 'undid the addition but not the multiplication.'),
        ],
        'moral': 'f⁻¹ undoes f; it is not 1 divided by f.',
        'params': {'a': a, 'b': b}, 'steps': 2,
    }


def fn_inverse_quadratic(r):
    h = r.randint(1, 6)
    k = r.choice([v for v in range(-6, 7) if v])
    right = h + sp.sqrt(x - k)
    return {
        'title': 'Undo it',
        'prompt': f'f(x) = ({shifted(h)})²{plus(k)}, for x ≥ {h}. What is the inverse function f⁻¹(x)?',
        'right': (f'{h} + √({shifted(k)})', right),
        'reason': f'Undo the steps in reverse: {"subtract" if k > 0 else "add"} {abs(k)}, take the principal square root (since x ≥ {h}, x {MINUS} {h} ≥ 0), then add {h}.',
        'wrongs': [
            (f'{h} {MINUS} √({shifted(k)})', h - sp.sqrt(x - k), f'took the negative root, but f only uses x ≥ {h}, so x {MINUS} {h} isn\'t negative.'),
            (f'√({shifted(k)}) {MINUS} {h}', sp.sqrt(x - k) - h, f'subtracted {h} at the end instead of adding it back.'),
            (f'1/(({shifted(h)})²{plus(k)})', 1 / ((x - h) ** 2 + k), 'took the reciprocal: f⁻¹ means the inverse function, not 1/f.'),
        ],
        'moral': 'Undo the steps in reverse order, and keep the root that matches the domain.',
        'params': {'h': h, 'k': k}, 'steps': 3,
    }


FCOMP = [
    ('x²{c}', lambda c: x ** 2 + c, 'square'),
    ('2x{c}', lambda c: 2 * x + c, 'double'),
    ('3x{c}', lambda c: 3 * x + c, 'triple'),
]


def fn_composition(r):
    fi = r.randrange(len(FCOMP))
    fw, fexpr, _ = FCOMP[fi]
    c = r.choice([v for v in range(-5, 6) if v])
    d = r.choice([v for v in range(-5, 6) if v])
    t = r.choice([v for v in range(-3, 5) if v])
    f = fexpr(c)
    g = x + d
    fs, gs = fw.format(c=plus(c)), f'x{plus(d)}'
    gt = t + d
    right = int(f.subs(x, gt))
    gf = int(f.subs(x, t)) + d
    prod = int(f.subs(x, t)) * (t + d)
    add = int(f.subs(x, t)) + t + d
    return {
        'title': 'Inside first',
        'prompt': f'f(x) = {fs} and g(x) = {gs}. What is f(g({n(t)}))?',
        'right': (n(right), right),
        'reason': f'Inside first: g({n(t)}) = {n(gt)}, then f({n(gt)}) = {n(right)}.',
        'wrongs': [
            (n(gf), gf, f'did f first: that\'s g(f({n(t)})).'),
            (n(prod), prod, f'multiplied f({n(t)}) by g({n(t)}).'),
            (n(add), add, f'added f({n(t)}) and g({n(t)}).'),
        ],
        'moral': 'In f(g(x)), the inside function goes first.',
        'params': {'f': fi, 'c': c, 'd': d, 't': t}, 'steps': 2,
    }


# ---------------------------------------------------------------- exponentials

def ex_step(r):
    c = r.randint(2, 5)
    b = r.randint(2, 5)
    d = r.choice([2, 3])
    factor = b ** d
    return {
        'title': 'Step by step',
        'prompt': f'y = {c}·{b}ˣ. When x goes up by {d}, what happens to y?',
        'right': (f'It is multiplied by {factor}', ('times', factor)),
        'reason': f'Each step of 1 in x multiplies y by {b}, so {d} steps multiply it by {b}{sup(d)} = {factor}. The {c} out front never changes.',
        'wrongs': [
            (f'It is multiplied by {b * d}', ('times', b * d), f'multiplied {b} by {d} instead of raising it to the power {d}.'),
            (f'It goes up by {factor}', ('plus', factor), 'added instead of multiplying: exponential growth multiplies.'),
            (f'It is multiplied by {c * factor}', ('times', c * factor), f'included the starting value {c}, which stays the same.'),
        ],
        'moral': 'Exponential growth multiplies by the same factor for each equal step.',
        'params': {'c': c, 'b': b, 'd': d}, 'steps': 1,
    }


def ex_doubling(r):
    m, verb = r.choice([(2, 'doubles'), (2, 'doubles'), (3, 'triples'), (10, 'grows tenfold')])
    p = r.randint(2, 6)
    k = r.randint(2, 5) if m < 10 else r.randint(2, 3)
    t = p * k
    thing = r.choice(['A population', 'A colony of bacteria', 'An investment', 'The number of users'])
    right = m ** k
    return {
        'title': 'Repeated growth',
        'prompt': f'{thing} {verb} every {p} years. By how much does it multiply in {t} years?',
        'right': (f'×{right}', right),
        'reason': f'{t} years is {w(k)} periods of {p} years, and each multiplies by {m}: {m}{sup(k)} = {right}.',
        'wrongs': [
            (f'×{m * k}', m * k, f'multiplied {m} by the {w(k)} periods instead of multiplying by {m} {w(k)} times.'),
            (f'×{k}', k, f'counted the {w(k)} periods as the factor.'),
            (f'×{m * t}', m * t, f'multiplied the {t} years by {m}.'),
        ],
        'moral': 'Repeated growth multiplies; it doesn\'t add.',
        'params': {'m': m, 'p': p, 't': t}, 'steps': 2,
    }


def ex_percent(r):
    rate = r.choice([10, 20, 50])
    k = r.randint(2, 4)
    down = r.choice([False, False, True])
    g = F(100 - rate if down else 100 + rate, 100)
    right = g ** k
    simple = 1 - F(rate * k, 100) if down else 1 + F(rate * k, 100)
    need(simple > 0, 'simple decline below zero')
    verb = 'loses' if down else 'grows by'
    return {
        'title': 'Percent by percent',
        'prompt': f'A quantity {verb} {rate}% each year. By what factor has it changed after {w(k)} years?',
        'right': (f'×{dec(right)}', right),
        'reason': f'Each year multiplies it by {dec(g)}, so {w(k)} years multiply it by {dec(g)}{sup(k)} = {dec(right)}.',
        'wrongs': [
            (f'×{dec(simple)}', simple, f'{"took off" if down else "added"} {rate}% of the starting amount each year, but each year\'s {rate}% is of the amount then.'),
            (f'×{dec(g * k)}', g * k, f'multiplied the yearly factor by {k} instead of raising it to the power {k}.'),
            (f'×{dec(g)}', g, 'that\'s one year.'),
        ],
        'moral': 'A steady percent change multiplies by the same factor every year.',
        'params': {'rate': rate, 'k': k, 'down': down}, 'steps': 2,
    }


def ex_same_base(r):
    b = r.randint(2, 5)
    m = r.randint(2, 6)
    k = r.randint(2, 5)
    op = r.choice(['product', 'power', 'quotient'])
    if op == 'product':
        shown, rexp = f'{b}{sup(m)} · {b}{sup(k)}', m + k
        wrongs = [(f'{b}{sup(m * k)}', b ** (m * k), 'multiplied the powers.'),
                  (f'{b * b}{sup(m + k)}', (b * b) ** (m + k), 'multiplied the bases too.'),
                  (f'{b * b}{sup(m * k)}', (b * b) ** (m * k), 'multiplied both the bases and the powers.')]
        reason = f'Same base: add the powers. {b}{sup(m)} · {b}{sup(k)} = {b}{sup(m + k)}.'
        moral = 'Multiply powers of the same base by adding exponents.'
    elif op == 'power':
        shown, rexp = f'({b}{sup(m)}){sup(k)}', m * k
        need(m + k != m * k, 'sum equals product')
        wrongs = [(f'{b}{sup(m + k)}', b ** (m + k), 'added the powers: that rule is for multiplying two powers.'),
                  (f'{b}{sup(m ** k)}' if m ** k < 100 else f'{b}^({m}{sup(k)})', b ** (m ** k), f'raised the exponent {m} to the power {k}.'),
                  (f'{b * k}{sup(m)}', (b * k) ** m, f'multiplied the base by {k}.')]
        reason = f'A power of a power multiplies the exponents: {k} copies of {b}{sup(m)} make {b}{sup(m * k)}.'
        moral = 'A power of a power multiplies the exponents.'
    else:
        need(m > k, 'needs the larger power on top')
        need(m % k != 0 or m // k != m - k, 'quotient and difference agree')
        shown, rexp = f'{b}{sup(m)} ÷ {b}{sup(k)}', m - k
        wrongs = [(f'{b}{sup(F(m, k))}' if m % k == 0 else f'{b}^({m}/{k})', sp.Integer(b) ** sp.Rational(m, k), 'divided the powers.'),
                  ('1', 1, 'divided the bases too, as if the powers didn\'t matter.'),
                  (f'{b}{sup(m + k)}', b ** (m + k), 'added the powers: that rule is for multiplying.')]
        reason = f'Same base: subtract the powers. {b}{sup(m)} ÷ {b}{sup(k)} = {b}{sup(m - k)}.'
        moral = 'Divide powers of the same base by subtracting exponents.'
    return {
        'title': 'Powers of one base',
        'prompt': f'Which equals {shown}?',
        'right': (f'{b}{sup(rexp)}', sp.Integer(b) ** rexp), 'reason': reason, 'wrongs': wrongs, 'moral': moral,
        'params': {'b': b, 'm': m, 'k': k, 'op': op}, 'steps': 2,
    }


def ex_half_life(r):
    T = r.randint(2, 12)
    k = r.randint(2, 5)
    t = T * k
    need(t <= 20, 'too many years for a readable fraction')
    thing = r.choice(['A radioactive sample', 'A medicine in the blood', 'A pollutant in a lake'])
    right = F(1, 2 ** k)
    return {
        'title': 'Half and half again',
        'prompt': f'{thing} has a half-life of {T} {"years" if "sample" in thing or "lake" in thing else "hours"}. What fraction is left after {t} {"years" if "sample" in thing or "lake" in thing else "hours"}?',
        'right': (n(right), right),
        'reason': f'{t} is {w(k)} half-lives, and each halves what is left: (1/2){sup(k)} = {n(right)}.',
        'wrongs': [
            (n(F(1, 2 * k)), F(1, 2 * k), f'divided by 2 × {k}, but halving {w(k)} times divides by 2{sup(k)}.'),
            (n(F(1, 2 ** t)), F(1, 2 ** t), f'counted every {"year" if "sample" in thing or "lake" in thing else "hour"} as a half-life.'),
            (n(F(1, 2 ** (k - 1))), F(1, 2 ** (k - 1)), 'counted one half-life too few.'),
        ],
        'moral': 'Each half-life halves what is left, so the halvings multiply.',
        'params': {'T': T, 't': t}, 'steps': 2,
    }


# ---------------------------------------------------------------- logarithms

def lg_value(r):
    b = r.choice([2, 3, 5, 10])
    k = r.randint(2, 6 if b < 10 else 5)
    N = b ** k
    need(N <= 100000, 'too large')
    return {
        'title': 'What power?',
        'prompt': f'What is {lg(b)} {N:,}?' + (' (log means base 10.)' if b == 10 else ''),
        'right': (str(k), k),
        'reason': f'{lg(b)} {N:,} asks: {b} to what power is {N:,}? {b}{sup(k)} = {N:,}, so it is {k}.',
        'wrongs': [
            (n(F(N, b)), F(N, b), f'divided {N:,} by {b}: a log asks for a power, not a quotient.'),
            (str(k + 1), k + 1, f'counted the numbers 1, {b}, {b * b}, … up to {N:,}, but 1 is {b}⁰.'),
            (str(k - 1), k - 1, f'counted the multiplications in {" × ".join([str(b)] * k)}, not the factors.'),
        ],
        'moral': 'A logarithm is an exponent: the power you raise the base to.',
        'params': {'b': b, 'N': N}, 'steps': 1,
    }


a_, b_ = sp.symbols('a b', positive=True)
p_, q_ = sp.symbols('p q', positive=True)
u_, v_ = sp.symbols('u v', positive=True)
LETTERS = [(a_, b_, 'a', 'b'), (p_, q_, 'p', 'q'), (u_, v_, 'u', 'v')]


def lg_rules(r):
    A, B, sa, sb = r.choice(LETTERS)
    rule = r.choice(['product', 'quotient', 'power'])
    if rule == 'product':
        shown, right = f'log({sa}·{sb})', (f'log {sa} + log {sb}', sp.log(A) + sp.log(B))
        wrongs = [(f'log {sa} · log {sb}', sp.log(A) * sp.log(B), 'moved the multiplication outside the logs.'),
                  (f'log({sa} + {sb})', sp.log(A + B), 'turned the product into a sum inside the log.'),
                  (f'{sa} · log {sb}', A * sp.log(B), f'treated {sa} like a power.')]
        reason = f'A log turns multiplication into addition: log({sa}·{sb}) = log {sa} + log {sb}.'
        moral = 'Logs turn products into sums, not products into products.'
        k = 0
    elif rule == 'quotient':
        shown, right = f'log({sa}/{sb})', (f'log {sa} {MINUS} log {sb}', sp.log(A) - sp.log(B))
        wrongs = [(f'log {sa} / log {sb}', sp.log(A) / sp.log(B), 'moved the division outside the logs.'),
                  (f'log({sa} {MINUS} {sb})', sp.log(A - B), 'turned the quotient into a difference inside the log.'),
                  (f'log {sa} + log {sb}', sp.log(A) + sp.log(B), 'used the product rule: dividing subtracts.')]
        reason = f'A log turns division into subtraction: log({sa}/{sb}) = log {sa} {MINUS} log {sb}.'
        moral = 'Logs turn quotients into differences.'
        k = 0
    else:
        k = r.randint(2, 5)
        shown, right = f'log({sa}{sup(k)})', (f'{k} log {sa}', k * sp.log(A))
        wrongs = [(f'(log {sa}){sup(k)}', sp.log(A) ** k, 'raised the log to the power, instead of bringing the power down.'),
                  (f'{k} + log {sa}', k + sp.log(A), f'added the {k} instead of multiplying by it.'),
                  (f'log({k}{sa})', sp.log(k * A), f'multiplied by {k} inside the log.')]
        reason = f'A power inside a log comes out in front: log({sa}{sup(k)}) = {k} log {sa}.'
        moral = 'A power inside a log becomes a multiplier in front.'
    return {
        'title': 'Log rules',
        'prompt': f'Which equals {shown}, for positive {sa} and {sb}?' if rule != 'power' else f'Which equals {shown}, for positive {sa}?',
        'right': right, 'reason': reason, 'wrongs': wrongs, 'moral': moral,
        'params': {'letters': [sa, sb], 'rule': rule, 'k': k}, 'steps': 1,
    }


def lg_solve(r):
    b = r.choice([2, 3, 4, 5, 10])
    k = r.randint(2, 4 if b < 10 else 3)
    right = b ** k
    return {
        'title': 'Solve for x',
        'prompt': f'Solve {lg(b)} x = {k}.' + (' (log means base 10.)' if b == 10 else ''),
        'right': (f'x = {right:,}', right),
        'reason': f'{lg(b)} x = {k} means {b}{sup(k)} = x, so x = {right:,}.',
        'wrongs': [
            (f'x = {k ** b:,}', k ** b, f'swapped the base and the power: that\'s {k}{sup(b)}.'),
            (f'x = {b * k}', b * k, f'multiplied {b} by {k} instead of raising it to the power.'),
            (f'x = {n(F(k, b))}', F(k, b), f'divided {k} by {b}.'),
        ],
        'moral': 'logₐ x = k means aᵏ = x.',
        'params': {'b': b, 'k': k}, 'steps': 2,
    }


def lg_extraneous(r):
    options = []
    for b in (2, 3, 10):
        for m in range(1, 5):
            for k in range(1, 10):
                c = b ** m
                # x(x − k) = c with a whole root above k
                for root in range(k + 1, 200):
                    if root * (root - k) == c:
                        options.append((b, m, k, root))
    b, m, k, root = r.choice(options)
    other = k - root  # the second root of x² − kx − c = 0
    need(other != root, 'one root')
    added = F(b ** m + k, 2)
    return {
        'title': 'Check every answer',
        'prompt': f'Solve {lg(b)} x + {lg(b)}(x {MINUS} {k}) = {m}.' + (' (log means base 10.)' if b == 10 else ''),
        'right': (f'x = {root}', frozenset({root})),
        'reason': f'Adding logs multiplies: x(x {MINUS} {k}) = {f"{b}{sup(m)} = " if m > 1 else ""}{b ** m}, so x = {root} or x = {n(other)}. But x = {n(other)} makes log x the log of a negative number, which isn\'t a real number. Only x = {root} works.',
        'wrongs': [
            (f'x = {root} or x = {n(other)}', frozenset({root, other}), 'kept both roots without checking them in the original.'),
            (f'x = {n(other)}', frozenset({other}), 'kept the root that fails: log of a negative number isn\'t real.'),
            (f'x = {n(added)}', frozenset({added}), 'added the insides instead of multiplying them: log A + log B is log(AB).'),
        ],
        'moral': 'Solving can add false answers: check each one in the original.',
        'params': {'b': b, 'm': m, 'k': k}, 'steps': 3,
    }


def lg_exp_solve(r):
    b = r.choice([2, 3, 5])
    N = r.choice([v for v in range(5, 60) if all(v != b ** i for i in range(1, 7))])
    return {
        'title': 'Bring down the power',
        'prompt': f'Solve {b}ˣ = {N}. (log can be any base, the same throughout.)',
        'right': (f'x = log {N} / log {b}', sp.log(N) / sp.log(b)),
        'reason': f'Take logs of both sides: x · log {b} = log {N}, so x = log {N} / log {b}, about {mlog(N) / mlog(b):.3f}.',
        'wrongs': [
            (f'x = {n(F(N, b))}', F(N, b), f'divided {N} by {b}: the unknown is a power, not a factor.'),
            (f'x = log {N} {MINUS} log {b}', sp.log(N) - sp.log(b), 'subtracted the logs: that\'s log of the quotient, not the quotient of the logs.'),
            (f'x = (log {N})/{b}', sp.log(N) / b, f'divided by {b} instead of by log {b}.'),
        ],
        'moral': 'Logs bring an unknown power down to where you can solve for it.',
        'params': {'b': b, 'N': N}, 'steps': 3,
    }


# ---------------------------------------------------------------- polynomials

def pl_roots(r):
    a = r.randint(1, 9)
    b = r.choice([v for v in range(1, 10) if v != a])
    return {
        'title': 'Where it crosses',
        'prompt': f'Where does y = (x {MINUS} {a})(x + {b}) cross the x-axis?',
        'right': (f'At x = {a} and x = {MINUS}{b}', frozenset({a, -b})),
        'reason': f'A product is zero when a factor is zero: x {MINUS} {a} = 0 at x = {a}, and x + {b} = 0 at x = {MINUS}{b}.',
        'wrongs': [
            (f'At x = {MINUS}{a} and x = {b}', frozenset({-a, b}), 'took the numbers with the signs shown, but a factor (x − r) is zero at x = r.'),
            (f'At x = {a} and x = {b}', frozenset({a, b}), f'dropped the sign for the second factor: x + {b} is zero at x = {MINUS}{b}.'),
            (f'At x = {a} only', frozenset({a}), 'found one factor\'s zero but not the other.'),
        ],
        'moral': 'A factor (x − r) is zero at x = r: watch the sign.',
        'params': {'a': a, 'b': b}, 'steps': 1,
    }


def pl_intercept(r):
    c = r.choice([2, 3, -2, -3])
    a = r.randint(1, 9)
    b = r.choice([v for v in range(1, 10) if v != a])
    lead = '' if c == 1 else f'{n(c)}'
    right = -c * a * b
    return {
        'title': 'Where it starts',
        'prompt': f'Where does y = {lead}(x {MINUS} {a})(x + {b}) cross the y-axis?',
        'right': (f'At y = {n(right)}', right),
        'reason': f'The y-axis is where x = 0: y = {lead + " × " if lead else ""}(0 {MINUS} {a})(0 + {b}) = {n(right)}.',
        'wrongs': [
            (f'At y = {n(-right)}', -right, f'lost the minus sign: (0 {MINUS} {a}) is {MINUS}{a}.'),
            (f'At y = {n(c * (b - a))}', c * (b - a), 'added the two factors\' values instead of multiplying them.'),
            (f'At y = {n(-a * b)}', -a * b, f'forgot the {n(c)} in front.'),
        ],
        'moral': 'The y-intercept is the value at x = 0: put 0 in everywhere.',
        'params': {'c': c, 'a': a, 'b': b}, 'steps': 1,
    }


ENDS = {
    (1, 0): 'Up on both ends', (-1, 0): 'Down on both ends',
    (1, 1): 'Down on the left, up on the right', (-1, 1): 'Up on the left, down on the right',
}


def pl_end(r):
    deg = r.randint(2, 5)
    c = r.choice([-4, -3, -2, -1, 1, 2, 3, 4])
    p = r.choice([v for v in range(-9, 10) if v])
    q = r.choice([v for v in range(-9, 10) if v])
    lead = '' if c == 1 else ('−' if c == -1 else n(c))
    mid = f'x{sup(deg - 1) if deg > 2 else ""}'
    middle = (f' + {mid}' if p == 1 else f' {MINUS} {mid}' if p == -1 else f'{plus(p)}{mid}')
    expr = f'y = {lead}x{sup(deg)}{middle}{plus(q)}'
    s, odd = (1 if c > 0 else -1), deg % 2
    right = ENDS[(s, odd)]
    return {
        'title': 'Far out',
        'prompt': f'For very large positive and negative x, how does the graph of {expr} behave?',
        'right': (right, right),
        'reason': f'Far out, the leading term {lead}x{sup(deg)} outgrows the rest. Its power is {"odd" if odd else "even"}, so the two ends go {"opposite ways" if odd else "the same way"}, and its sign is {"positive" if c > 0 else "negative"}, so the right end goes {"up" if c > 0 else "down"}.',
        'wrongs': [
            (ENDS[(-s, odd)], ENDS[(-s, odd)], 'ignored the sign of the leading coefficient.'),
            (ENDS[(s, 1 - odd)], ENDS[(s, 1 - odd)], 'ignored whether the leading power is odd or even.'),
            (ENDS[(-s, 1 - odd)], ENDS[(-s, 1 - odd)], 'got both wrong: check the sign and the power of the leading term separately.'),
        ],
        'moral': 'Far from 0, the leading term decides everything.',
        'params': {'deg': deg, 'c': c, 'p': p, 'q': q}, 'steps': 2,
    }


def pl_multiplicity(r):
    a = r.choice([v for v in range(-6, 7) if v])
    b = r.choice([v for v in range(-6, 7) if v and abs(v) != abs(a)])
    e = r.choice([1, 2, 3])
    names = {1: 'It crosses the axis', 2: 'It touches the axis and turns back', 3: 'It crosses the axis, flattening out as it does'}
    factor = f'({shifted(a)}){sup(e) if e > 1 else ""}'
    mistakes = {
        1: 'that\'s for a factor to the first power, which changes sign there.' if e != 1 else '',
        2: 'that\'s for an even power, which doesn\'t change sign.',
        3: 'that\'s for an odd power of 3 or more, which crosses but flattens.',
    }
    wrongs = [(names[o], names[o], mistakes[o] if o != 1 else 'a single factor crosses, but this one is raised to a power.') for o in (1, 2, 3) if o != e]
    wrongs.append(('It doesn\'t meet the axis there', 'misses', f'the factor is zero at x = {n(a)}, so y is 0 there.'))
    return {
        'title': 'Touch or cross?',
        'prompt': f'What does the graph of y = {factor}({shifted(b)}) do at x = {n(a)}?',
        'right': (names[e], names[e]),
        'reason': {1: f'y is 0 at x = {n(a)}, and the factor ({shifted(a)}) changes sign there, so the graph crosses.',
                   2: f'y is 0 at x = {n(a)}, but ({shifted(a)})² is never negative, so y keeps its sign on both sides: the graph touches and turns back.',
                   3: f'y is 0 at x = {n(a)}, and ({shifted(a)})³ changes sign, so the graph crosses; the cube makes it flat there.'}[e],
        'wrongs': wrongs,
        'moral': 'Even powers touch, odd powers cross.',
        'params': {'a': a, 'b': b, 'e': e}, 'steps': 3,
    }


def pl_constant(r):
    roots = r.sample([v for v in range(-5, 6) if v], 3)
    c = r.choice([1, 2, 3, -1, -2])
    right = c * (-roots[0]) * (-roots[1]) * (-roots[2])
    prod = roots[0] * roots[1] * roots[2]
    shown = ', '.join(n(v) for v in sorted(roots))
    return {
        'title': 'From the roots',
        'prompt': f'A cubic polynomial has roots {shown}, and its leading coefficient is {n(c)}. What is its constant term?',
        'right': (n(right), right),
        'reason': f'It is {n(c)}(x {MINUS} r₁)(x {MINUS} r₂)(x {MINUS} r₃). The constant term is {n(c)} × ({n(-roots[0])}) × ({n(-roots[1])}) × ({n(-roots[2])}) = {n(right)}.',
        'wrongs': [
            (n(c * prod), c * prod, 'multiplied the roots themselves, but each factor is (x − r), so each brings −r.'),
            (n(-prod), -prod, f'forgot the leading coefficient {n(c)}.'),
            (n(c * (roots[0] + roots[1] + roots[2])), c * (roots[0] + roots[1] + roots[2]), 'added the roots instead of multiplying.'),
        ],
        'moral': 'Each root r gives a factor (x − r): build the polynomial before you read off a number.',
        'params': {'roots': roots, 'c': c}, 'steps': 3,
    }


# ---------------------------------------------------------------- rates

def rt_slope(r):
    x1, x2 = r.sample(range(-6, 7), 2)
    y1, y2 = r.sample(range(-9, 10), 2)
    need(x2 != 0 and y2 != y1, 'flat or through 0')
    s = F(y2 - y1, x2 - x1)
    return {
        'title': 'Rise over run',
        'prompt': f'What is the average rate of change of a line through ({n(x1)}, {n(y1)}) and ({n(x2)}, {n(y2)})?',
        'right': (n(s), s),
        'reason': f'Change in y over change in x: ({n(y2)} {MINUS} {"(" + n(y1) + ")" if y1 < 0 else n(y1)}) / ({n(x2)} {MINUS} {"(" + n(x1) + ")" if x1 < 0 else n(x1)}) = {n(y2 - y1)}/{n(x2 - x1)}' + (f' = {n(s)}.' if F(y2 - y1, x2 - x1).denominator != abs(x2 - x1) or (x2 - x1) < 0 else '.'),
        'wrongs': [
            (n(F(x2 - x1, y2 - y1)), F(x2 - x1, y2 - y1), 'put the change in x over the change in y.'),
            (n(-s), -s, 'subtracted the y-values and the x-values in opposite orders.'),
            (n(F(y2, x2)), F(y2, x2), 'divided one point\'s y by its x, ignoring the other point.'),
        ],
        'moral': 'Rate of change is the change in y over the change in x, in the same order.',
        'params': {'p1': [x1, y1], 'p2': [x2, y2]}, 'steps': 1,
    }


def rt_linear(r):
    m = r.choice([v for v in range(-6, 7) if v])
    c = r.choice([v for v in range(-9, 10) if v])
    a, b = sorted(r.sample(range(-4, 9), 2))
    need(b != 0, 'right end at 0')
    f = lambda t: m * t + c
    lead = '' if m == 1 else ('−' if m == -1 else n(m))
    return {
        'title': 'Average rate',
        'prompt': f'f(x) = {lead}x{plus(c)}. What is the average rate of change of f from x = {n(a)} to x = {n(b)}?',
        'right': (n(m), m),
        'reason': f'(f({n(b)}) {MINUS} f({n(a)})) / ({n(b)} {MINUS} {"(" + n(a) + ")" if a < 0 else n(a)}) = {n(f(b) - f(a))}/{b - a} = {n(m)}. For a line, it is the slope everywhere.',
        'wrongs': [
            (n(f(b) - f(a)), f(b) - f(a), 'forgot to divide by the change in x.'),
            (n(F(f(b), b)), F(f(b), b), f'divided f({n(b)}) by {n(b)}, ignoring where it started.'),
            (n(c), c, 'took the constant term, which is where the line crosses the y-axis, not how steep it is.'),
        ],
        'moral': 'A line changes at the same rate everywhere: its slope.',
        'params': {'m': m, 'c': c, 'a': a, 'b': b}, 'steps': 1,
    }


def rt_quadratic(r):
    c = r.choice([1, 1, 2, 3, -1])
    d = r.choice([v for v in range(-5, 6)])
    a, b = sorted(r.sample(range(-3, 7), 2))
    f = lambda t: c * t * t + d
    lead = '' if c == 1 else ('−' if c == -1 else n(c))
    right = F(f(b) - f(a), b - a)
    need(b != 0, 'right end at 0')
    return {
        'title': 'Average rate',
        'prompt': f'f(x) = {lead}x²{plus(d)}. What is the average rate of change of f from x = {n(a)} to x = {n(b)}?',
        'right': (n(right), right),
        'reason': f'(f({n(b)}) {MINUS} f({n(a)})) / ({n(b)} {MINUS} {"(" + n(a) + ")" if a < 0 else n(a)}) = ({n(f(b))} {MINUS} {"(" + n(f(a)) + ")" if f(a) < 0 else n(f(a))}) / {b - a} = {n(right)}.',
        'wrongs': [
            (n(f(b) - f(a)), F(f(b) - f(a)), 'forgot to divide by the change in x.'),
            (n(F(f(b), b)), F(f(b), b), f'divided f({n(b)}) by {n(b)}, ignoring where it started.'),
            (n(2 * c * b), F(2 * c * b), f'used how steep the curve is at x = {n(b)} alone, not the average over the interval.'),
        ],
        'moral': 'An average rate of change compares the two ends: change in f over change in x.',
        'params': {'c': c, 'd': d, 'a': a, 'b': b}, 'steps': 2,
    }


def rt_exponential(r):
    base = r.choice([2, 3])
    a, b = sorted(r.sample(range(0, 6 if base == 2 else 5), 2))
    need(b - a >= 2 and b > 0, 'too short')
    right = F(base ** b - base ** a, b - a)
    return {
        'title': 'Average rate',
        'prompt': f'f(x) = {base}ˣ. What is the average rate of change of f from x = {a} to x = {b}?',
        'right': (n(right), right),
        'reason': f'({base}{sup(b)} {MINUS} {base}{sup(a)}) / ({b} {MINUS} {a}) = ({base ** b} {MINUS} {base ** a}) / {b - a} = {n(right)}.',
        'wrongs': [
            (n(F(base ** (b - a), b - a)), F(base ** (b - a), b - a), f'subtracted the exponents: {base}{sup(b)} {MINUS} {base}{sup(a)} isn\'t {base}{sup(b - a)}.'),
            (n(base ** b - base ** a), F(base ** b - base ** a), 'forgot to divide by the change in x.'),
            (n(F(base ** b, b)), F(base ** b, b), f'divided f({b}) by {b}, ignoring where it started.'),
        ],
        'moral': 'Subtract the values, not the exponents.',
        'params': {'base': base, 'a': a, 'b': b}, 'steps': 3,
    }


# ---------------------------------------------------------------- Sunday capstones

def cap_inverse_shifted(r):
    b = r.choice([2, 3, 10])
    h = r.choice([v for v in range(-4, 5) if v])
    k = r.choice([v for v in range(-4, 5) if v])
    L = lg(b)
    g = f'{b}ˣ{("⁻" + sup(h)) if h > 0 else ("⁺" + sup(-h))}{plus(k)}'
    right = sp.log(x - k) / sp.log(b) + h
    return {
        'title': 'Undo a shifted exponential',
        'prompt': f'g(x) = {g}. What is the inverse function g⁻¹(x)?' + (' (log means base 10.)' if b == 10 else ''),
        'right': (f'{L}({shifted(k)}){plus(h)}', right),
        'reason': f'Undo the steps in reverse: {"subtract" if k > 0 else "add"} {abs(k)}, take {L} to undo the power of {b}, then {"add" if h > 0 else "subtract"} {abs(h)}. Check: g({L}({shifted(k)}){plus(h)}) = x.',
        'wrongs': [
            (f'{L}({shifted(-k)}){plus(-h)}', sp.log(x + k) / sp.log(b) - h, 'undid both shifts the wrong way.'),
            (f'{L}(x){plus(h - k)}', sp.log(x) / sp.log(b) + h - k, f'undid the {plus(k).strip()} after the log, but it has to come off first.'),
            (f'1/({g})', 1 / (sp.Integer(b) ** (x - h) + k), 'took the reciprocal: g⁻¹ means the inverse function, not 1/g.'),
        ],
        'moral': 'To invert, undo the last step first: the shifts, the exponential, then the inside shift.',
        'params': {'b': b, 'h': h, 'k': k}, 'steps': 5,
    }


def cap_half_lives(r):
    N = r.choice([10, 20, 30, 50, 100, 200, 500, 1000, 5000, 10000])
    unit = r.choice(['hour', 'day', 'year'])
    need(N & (N - 1) != 0, 'power of two')
    right = ceil(mlog(N, 2))
    below = right - 1
    need(2 ** below < N, 'boundary')
    return {
        'title': 'How many halvings?',
        'prompt': f'A substance halves every {unit}. After how many whole {unit}s is less than 1/{N:,} of it left?',
        'right': (str(right), right),
        'reason': f'After k {unit}s, (1/2)ᵏ is left. 2{sup(below)} = {2 ** below:,} is still below {N:,}, but 2{sup(right)} = {2 ** right:,} passes it, so it takes {right} {unit}s. In logs: k > log₂ {N:,} ≈ {mlog(N, 2):.2f}.',
        'wrongs': [
            (str(below), below, f'stopped one {unit} early: after {below}, 1/{2 ** below:,} is left, more than 1/{N:,}.'),
            (n(F(N, 2)), F(N, 2), f'halved {N:,} once, but each {unit} halves again: the halvings multiply.'),
            (str(len(str(N)) - 1), len(str(N)) - 1, f'counted the zeros in {N:,}, as if each {unit} divided by 10, not 2.'),
        ],
        'moral': 'Repeated halving needs a logarithm, base 2, to count the steps.',
        'params': {'N': N}, 'steps': 5,
    }


def cap_domain_composition(r):
    a = r.choice([v for v in range(-8, 9) if v])
    order = r.choice(['fg', 'gf'])
    f, g = '√x', f'x{plus(-a)}'
    if order == 'fg':
        right = (f'x ≥ {n(a)}', sp.Interval(a, sp.oo))
        wrongs = [
            ('x ≥ 0', sp.Interval(0, sp.oo), 'used the domain of f alone, but f receives g(x), which must be zero or more.'),
            (f'x ≥ {n(-a)}', sp.Interval(-a, sp.oo), f'flipped the sign of the {abs(a)}.'),
            ('All real numbers', sp.S.Reals, 'forgot that the square root needs what\'s inside to be zero or more.'),
        ]
        reason = f'f(g(x)) = √({shifted(a)}), so {shifted(a)} ≥ 0: x ≥ {n(a)}.'
    else:
        right = ('x ≥ 0', sp.Interval(0, sp.oo))
        wrongs = [
            (f'x ≥ {n(a)}', sp.Interval(a, sp.oo), 'worked out f(g(x)) instead: here the square root comes first, on x itself.'),
            ('All real numbers', sp.S.Reals, 'used the domain of g alone, but √x needs x ≥ 0 before g is applied.'),
            (f'x ≥ {n(-a)}', sp.Interval(-a, sp.oo), 'shifted the domain, but subtracting after the root changes only the outputs.'),
        ]
        reason = f'g(f(x)) = √x{plus(-a)}: the root needs x ≥ 0, and subtracting afterward changes nothing about which x are allowed.'
    return {
        'title': 'Which inputs work?',
        'prompt': f'f(x) = {f} and g(x) = {g}. For real numbers, what is the domain of {"f(g(x))" if order == "fg" else "g(f(x))"}?',
        'right': right, 'reason': reason, 'wrongs': wrongs,
        'moral': 'A composition needs every step to be defined, in order.',
        'params': {'a': a, 'order': order}, 'steps': 4,
    }


def cap_parabola_min(r):
    a, b = sorted(r.sample(range(-8, 9), 2))
    need((b - a) % 2 == 0, 'midpoint not whole')
    mid = (a + b) // 2
    right = -((b - a) // 2) ** 2
    need(a * b != right and mid != right, 'coincide')
    return {
        'title': 'How low does it go?',
        'prompt': f'What is the lowest value of y = ({shifted(a)})({shifted(b)})?',
        'right': (n(right), right),
        'reason': f'The roots are {n(a)} and {n(b)}, and the graph is symmetric, so the lowest point is halfway, at x = {n(mid)}: y = ({n(mid)} {MINUS} {"(" + n(a) + ")" if a < 0 else n(a)})({n(mid)} {MINUS} {"(" + n(b) + ")" if b < 0 else n(b)}) = {n(right)}.',
        'wrongs': [
            (n(a * b), a * b, 'gave the value at x = 0, where it crosses the y-axis.'),
            (n(mid), mid, 'gave where the lowest point is, not how low it goes.'),
            (n(-(b - a) ** 2), -(b - a) ** 2, 'used the whole gap between the roots instead of half of it.'),
        ],
        'moral': 'A parabola\'s turning point sits halfway between its roots.',
        'params': {'a': a, 'b': b}, 'steps': 4,
    }


def cap_rate_ratio(r):
    base = r.choice([2, 3, 4, 5])
    k = r.randint(2, 4 if base == 2 else 3)
    s = r.randint(0, 3)
    right = base ** k
    e0, e1, e2 = s, s + k, s + 2 * k
    return {
        'title': 'Faster and faster',
        'prompt': f'f(x) = {base}ˣ. How many times bigger is its average rate of change from x = {e1} to x = {e2} than from x = {e0} to x = {e1}?',
        'right': (str(right), right),
        'reason': f'Both stretches are {k} long. From {e0} to {e1} f rises by {base}{sup(e1)} {MINUS} {base}{sup(e0) if e0 != 1 else ""}; from {e1} to {e2} by {base}{sup(e2)} {MINUS} {base}{sup(e1)}, which is {base}{sup(k)} times as much. The ratio is {base}{sup(k)} = {right}.',
        'wrongs': [
            ('2', 2, 'thought the rate doubles because the x-values doubled; an exponential grows by a factor, not a step.'),
            (str(base), base, f'counted one factor of {base}, but the second stretch is {k} steps further along.'),
            (str(base * k), base * k, f'multiplied {base} by {k} instead of raising it to the power {k}.'),
        ],
        'moral': 'An exponential\'s rate of change grows in proportion to its value.',
        'params': {'base': base, 'k': k, 's': s}, 'steps': 5,
    }


# ---------------------------------------------------------------- the catalog

TEMPLATES = {
    # key: (concept, level, make)
    'tr-shift-h': ('transformations', 1, tr_shift_h),
    'tr-shift-v': ('transformations', 1, tr_shift_v),
    'tr-reflect': ('transformations', 1, tr_reflect),
    'tr-point-stretch': ('transformations', 2, tr_point_stretch),
    'tr-point-shift': ('transformations', 2, tr_point_shift),
    'tr-order': ('transformations', 3, tr_order),
    'tr-vertex': ('transformations', 3, tr_vertex),
    'fn-domain-sqrt': ('functions', 1, fn_domain_sqrt),
    'fn-evaluate': ('functions', 1, fn_evaluate),
    'fn-domain-fraction': ('functions', 2, fn_domain_fraction),
    'fn-inverse-linear': ('functions', 2, fn_inverse_linear),
    'fn-composition': ('functions', 3, fn_composition),
    'fn-inverse-quadratic': ('functions', 3, fn_inverse_quadratic),
    'ex-step': ('exponentials', 1, ex_step),
    'ex-doubling': ('exponentials', 2, ex_doubling),
    'ex-percent': ('exponentials', 2, ex_percent),
    'ex-same-base': ('exponentials', 3, ex_same_base),
    'ex-half-life': ('exponentials', 3, ex_half_life),
    'lg-value': ('logarithms', 1, lg_value),
    'lg-rules': ('logarithms', 2, lg_rules),
    'lg-solve': ('logarithms', 2, lg_solve),
    'lg-extraneous': ('logarithms', 3, lg_extraneous),
    'lg-exp-solve': ('logarithms', 3, lg_exp_solve),
    'pl-roots': ('polynomials', 1, pl_roots),
    'pl-intercept': ('polynomials', 1, pl_intercept),
    'pl-end': ('polynomials', 2, pl_end),
    'pl-multiplicity': ('polynomials', 3, pl_multiplicity),
    'pl-constant': ('polynomials', 3, pl_constant),
    'rt-slope': ('rates', 1, rt_slope),
    'rt-linear': ('rates', 1, rt_linear),
    'rt-quadratic': ('rates', 2, rt_quadratic),
    'rt-exponential': ('rates', 3, rt_exponential),
    # Sunday capstones mix several ideas; in Unlimited they are filed as "mixed", level 3.
    'cap-inverse-shifted': ('mixed', 4, cap_inverse_shifted),
    'cap-half-lives': ('mixed', 4, cap_half_lives),
    'cap-domain-composition': ('mixed', 4, cap_domain_composition),
    'cap-parabola-min': ('mixed', 4, cap_parabola_min),
    'cap-rate-ratio': ('mixed', 4, cap_rate_ratio),
}
