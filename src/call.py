#!/usr/bin/env python3
"""One phone call to a restaurant, drawn with one line.

The line is a single SVG path. It has the same points from the first frame to the
last and only their positions change: together they are the ringing phone, then the
voices, the words, the order, the kitchen's card and the tick. Call.at(t) says where
every point is at any moment.

    python3 src/call.py        writes assets/call{,-narrow}{,-still}.svg

Standard library only. The caller, the food and the price are made up.
"""
import os
from math import cos, exp, hypot, log, pi, sin

from pen import split, stroke, word

HERE = os.path.dirname(os.path.abspath(__file__))
SAID = ["two", "lamb", "wraps", "and", "a", "baklava", "for", "ada"]
WRITTEN = {"two": "2", "a": "1"}  # what a spoken word becomes in the order; "and" and "for" become the turns between rows

# When things happen, in seconds.
RINGS, PICKUP, NOTICE = [(.25, 1.125), (1.5625, 2.4375)], 2.45, (3.2, 7.9)
CALLER, SPOKEN, FOLD = 8.7, 15.0, (15.7, 18.1)
READ, TOTAL, ASK, YES = 18.4, 21.7, 22.8, 23.7
CARD, BUTTON, TABLET = (25.3, 26.7), (25.5, 26.7), [(26.875, 27.5), (27.75, 28.375)]
TAP, TICK, BACK, END = 29.3, (29.42, 30.1), (32.1, 33.8), 34.0


class Layout:
    def __init__(s, **k): s.__dict__.update(k)


WIDE = Layout(name="", w=846, h=430, say=.54, small=.27, rows=(92, 182, 272, 360), left=262, right=584, pad=50, line=214, table=352, phone=1.32,
              now=600, exit=130, font=18, stroke=4.3, tap=74, notice=["This call is recorded and handled by an AI assistant.", "Say “staff” anytime to reach a person."], below=112)
NARROW = Layout(name="-narrow", w=360, h=416, say=.41, small=.215, rows=(92, 176, 260, 346), left=50, right=310, pad=42, line=196, table=330, phone=1.12,
                now=262, exit=70, font=19.5, stroke=3.9, tap=62, notice=["This call is recorded and", "handled by an AI assistant.", "Say “staff” anytime to", "reach a person."], below=96)


def mix(a, b, u): return a + (b - a) * u
def noise(i, k=0): x = sin(i * 127.1 + k * 311.7) * 43758.5453; return x - x // 1
def bell(t): return 1 - 2 * abs((t * 16) % 2 - 1)  # a zigzag that turns sixteen times a second


def smooth(a, b, x):
    x = min(1, max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x)


def during(spans, t):
    for a, b in spans:
        if a < t < b: return smooth(a, a + .08, t) * (1 - smooth(b - .12, b, t))
    return 0


# ------------------------------------------------------------------ shapes: see pen.py for how they are stored
def through(k):
    """A smooth shape through the given knots."""
    n = len(k) - 1; out = [k[0]]
    for i in range(n):
        z, a, b, c = k[max(i - 1, 0)], k[i], k[i + 1], k[min(i + 2, n)]
        out += [(a[0] + (b[0] - z[0]) / 6, a[1] + (b[1] - z[1]) / 6), (b[0] - (c[0] - a[0]) / 6, b[1] - (c[1] - a[1]) / 6), b]
    return out


def blend(a, b, u, v=None):
    """Between two shapes. u, and v for heights if they differ, can be a number or a list with one per knot."""
    v = u if v is None else v; at = lambda q, j: q if isinstance(q, (int, float)) else q[(j + 1) // 3]
    return [(mix(p[0], q[0], at(u, j)), mix(p[1], q[1], at(v, j))) for j, (p, q) in enumerate(zip(a, b))]


def shake(s, d):
    """Push each knot of a shape up or down by d, taking its handles along so that the line stays smooth."""
    n = len(d) - 1; m = [(d[min(i + 1, n)] - d[max(i - 1, 0)]) / 6 for i in range(n + 1)]
    return [(x, y + d[(j + 1) // 3] + m[(j + 1) // 3] * (0, 1, -1)[j % 3]) for j, (x, y) in enumerate(s)]


def chain(parts):
    out = list(parts[0])
    for p in parts[1:]: a, b = out[-1], p[0]; out += [(mix(a[0], b[0], 1 / 3), mix(a[1], b[1], 1 / 3)), (mix(a[0], b[0], 2 / 3), mix(a[1], b[1], 2 / 3))] + p
    return out


def straight(x0, x1, y, n): return [(mix(x0, x1, j / (3 * n)), y) for j in range(3 * n + 1)]


class Ruler:
    """Straight lines and round corners, for the parts that are drawn and not written."""
    def __init__(s, x, y): s.p = [(x, y)]
    def line(s, x, y, n=1): a = s.p[-1]; s.p += [(mix(a[0], x, j / (3 * n)), mix(a[1], y, j / (3 * n))) for j in range(1, 3 * n + 1)]; return s
    def arc(s, r, *angles):
        """Quarter turns of radius r, each from one compass angle to the next (0 = right, 90 = down)."""
        for a, b in zip(angles, angles[1:]):
            x, y = s.p[-1]; a, b = a * pi / 180, b * pi / 180; k = .5523 * r * (1 if b > a else -1); cx, cy = x - r * cos(a), y - r * sin(a); ex, ey = cx + r * cos(b), cy + r * sin(b)
            s.p += [(x - k * sin(a), y + k * cos(a)), (ex + k * sin(b), ey - k * cos(b)), (ex, ey)]
        return s


class Spoken:
    """A piece of writing that starts as a straight line, turns into sound and settles into its letters."""
    def __init__(s, shape, seed, spread=.5):
        s.shape = shape; k = shape[::3]; n = len(k) - 1; s.y = shape[0][1]; hi, lo, v = [], [], -1e9
        for x, _ in k: v = max(v, x); hi.append(v)
        for x, _ in reversed(k): v = min(v, x); lo.append(v)
        s.x = [mix((a + b) / 2, mix(k[0][0], k[-1][0], i / n), spread) for i, (a, b) in enumerate(zip(hi, reversed(lo)))]
        # Each upstroke and downstroke of the pen is one swing of the voice.
        up = [i for i, q in enumerate(k) if abs(q[1] - s.y) > 1.5]; tall = max(abs(k[i][1] - s.y) for i in up); turns = [max(0, up[0] - 1)]
        for i in range(up[0], up[-1] + 1):
            if (k[i][1] - k[i - 1][1]) * (k[i + 1][1] - k[i][1]) < 0 and abs(k[i][1] - k[turns[-1]][1]) > tall * .09: turns.append(i)
        turns.append(min(n, up[-1] + 1)); s.wave = [0.] * (n + 1); at = lambda j: 0 if j in (0, len(turns) - 1) else (.5 + .5 * noise(j, seed)) * (-1) ** j
        for j, (p, q) in enumerate(zip(turns, turns[1:])):
            for i in range(p, q + 1): s.wave[i] = mix(at(j), at(j + 1), .5 - .5 * cos(pi * (i - p) / max(1, q - p)))
    def flat(s, y=None): return through([(x, s.y if y is None else y) for x in s.x])
    def at(s, t, start, speed, loud, late=.18):
        age = [t - start - (x - s.x[0]) / speed for x in s.x]
        if min(age) > 1: return s.shape
        return blend(through([(x, s.y + w * loud * smooth(-.34, -.06, a) * (1 + .3 * sin(t * 19 + i * .9))) for i, (x, w, a) in enumerate(zip(s.x, s.wave, age))]), s.shape, [smooth(late, late + .6, a) for a in age])


class Taut:
    """A shape that can be pulled straight like a string: small wiggles go first, then the loops, then the big bends."""
    def __init__(s, shape):
        s.shape = shape; k = shape[::3]; n = s.n = len(k) - 1; s.a, s.b = a, b = k[0], k[-1]; s.sin = [sin(pi * j / n) for j in range(2 * n)]; s.modes = []
        d = [(p[0] - mix(a[0], b[0], i / n), p[1] - mix(a[1], b[1], i / n)) for i, p in enumerate(k)]
        for m in range(1, n):
            w = [s.sin[i * m % (2 * n)] for i in range(1, n)]; s.modes.append((2 / n * sum(q[0] * v for q, v in zip(d[1:], w)), 2 / n * sum(q[1] * v for q, v in zip(d[1:], w))))
    def at(s, u, y):
        """u = 0 is the shape itself, u = 1 a straight line at height y."""
        if u <= 0: return s.shape
        n, a, b, h, out = s.n, s.a, s.b, 5e-6 * (exp(13.5 * u) - 1) * (150 / s.n) ** 1.2, []
        ms = [(m, p[0] * e, p[1] * e) for m, p in enumerate(s.modes, 1) for e in (exp(-m * m * h),) if e > 4e-4]
        for i in range(n + 1):
            x, q = mix(a[0], b[0], i / n), mix(a[1], b[1], i / n)
            for m, p, r in ms: v = s.sin[i * m % (2 * n)]; x += p * v; q += r * v
            out.append((x, mix(q, y, smooth(.35, 1, u))))
        loose = through(out); k = smooth(0, .3, u); keep = []
        for j, p in enumerate(loose):  # corners soften as the string gives
            o = (j + 1) // 3 * 3; keep.append((mix(out[o // 3][0] + s.shape[j][0] - s.shape[o][0], p[0], k), mix(out[o // 3][1] + s.shape[j][1] - s.shape[o][1], p[1], k)))
        return keep


# ------------------------------------------------------------------ the call
class Call:
    PRE, TOT, TURN, ANS = 112, 54, 12, 36  # pieces in the line before the sentence, and after it

    def __init__(s, L):
        s.L = L; s.half = min(290, L.w / 2 + 6); s.box = L.left - L.pad, L.right + L.pad, L.rows[0] - L.small * 230, L.rows[3] + 44; s.cx = (L.left + L.right) / 2
        s.desk(); s.sentence(); s.order(); s.answers()
        s.start = [1]  # the knot at which each part begins: before, the eight words, the total, the turn, the answer
        for p in s.flat(0, L.line): s.start.append(s.start[-1] + (len(p) - 1) // 3 + 1)

    def desk(s):
        """A desk phone standing on the line: handset, body and dial without lifting the pen."""
        runs = ["-190,0 -118,0", "-118,0 -112,34 -92,82 -62,106", "-62,106 -60,130",
                "-60,130 -84,112 -122,108 -146,132 -132,172 -70,194 0,199 70,194 132,172 146,132 122,108 84,112 60,130", "60,130 0,146 -60,130", "-60,130 -62,106", "-62,106 0,106", "0,106 0,90",
                "0,90 -26,79 -37,53 -26,27 0,16 26,27 37,53 26,79 0,90", "0,90 0,106", "0,106 62,106", "62,106 60,130", "60,130 62,106", "62,106 92,82 112,34 118,0", "118,0 -118,0", "-118,0 118,0", "118,0 190,0"]
        p = split(stroke([[tuple(map(float, q.split(","))) for q in r.split()] for r in runs]), s.PRE); L = s.L
        s.phone = Taut([(L.w / 2 + x * L.phone, L.table - y * L.phone) for x, y in p]); s.lift = [smooth(108, 128, y) for _, y in p[::3]]

    def sentence(s):
        """The sentence as it is said: one long line of writing that runs on past the frame."""
        L = s.L; x = L.w / 2 + s.half + 40; s.said = []; s.from_x = x
        for i, w in enumerate(SAID):
            p, wide = word(w); n = max((len(p) - 1) // 3, (len(word(WRITTEN.get(w, w))[0]) - 1) // 3)
            s.said.append(Spoken([(x + a * L.say, L.line - b * L.say) for a, b in split(p, n)], i)); x += wide * L.say
        s.to_x = x; s.speed = (x - s.from_x) / (SPOKEN - CALLER)

    def turn(s, x, r, n):
        """From x in one row, round under it as a rule, and round again to the start of the next."""
        L = s.L; y, y2 = L.rows[r], L.rows[r + 1]; d = L.small * 118; h = (y2 - y - d) / 2; m = (n - 4) // 4
        return Ruler(x, y).line(L.right, y, m).arc(d / 2, -90, 0, 90).line(L.left, y + d, n - 4 - m).arc(h, 270, 180, 90).p

    def order(s):
        """The same words as an order: three rows, joined by the line turning back under each one."""
        L = s.L; x, r, s.rows = L.left, 0, []; put = lambda p, x, y, k: [(x + a * k, y - b * k) for a, b in p]
        for w, sp in zip(SAID, s.said):
            n = len(sp.x) - 1
            if w in ("and", "for"): s.rows.append(s.turn(x, r, n)); x = L.left; r += 1; continue
            p, wide = word(WRITTEN.get(w, w), lead=58 if w in ("lamb", "baklava") else 34); s.rows.append(split(put(p, x, L.rows[r], L.small), n)); x += wide * L.small
        assert max(q[0] for p in s.rows for q in p) < L.right + L.pad
        p, wide = word("$31", lead=0, tail=0); x0 = L.right - wide * L.small; y = L.rows[2]
        s.gap = Ruler(x, y).line(x0, y).p; s.sum = Spoken(split(put(p, x0, y, L.small), s.TOT - 2), 9); s.last = s.turn(L.right, 2, s.TURN)

    def answers(s):
        """The bottom row: "yes", then the button, then the tick."""
        L = s.L; l, r, y = L.left, L.right, L.rows[3]; p, wide = word("yes"); k = L.small * 1.12; x = mix(l, r, .76) - wide * k / 2; n = (len(p) - 1) // 3
        s.yes = Spoken(Ruler(l, y).line(x, y, s.ANS - n - 2).p + [(x + a * k, y - b * k) for a, b in p][1:] + Ruler(x + wide * k, y).line(r, y, 2).p[1:], 3, spread=.12)  # clear of the question on its left
        h = 24; m = (s.ANS - 6) // 3; s.pill = Ruler(l, y).arc(h, 180, 270).line(r - h, y - h, m).arc(h, 270, 360, 450).line(l + h, y + h, m).arc(h, 90, 180, 270).line(r - h, y - h, m).arc(h, 270, 360).p
        z, c = y + 20, s.cx - 8; t = Ruler(l, y); t.p += [(l + 26, y), (l + 34, z), (l + 60, z)]
        s.tick = t.line(c, z, 9).line(c - 21, z - 22, 4).line(c, z, 4).line(c + 42, z - 50, 5).line(c, z, 5).line(r, z, 8).p
        assert len(s.yes.shape) == len(s.pill) == len(s.tick) == 3 * s.ANS + 1

    def frame(s, g):
        """The line coming in from the left, looped once around the order. g opens the loop from nothing."""
        L = s.L; y = L.rows[0]; l, r, t, b = s.box; r, t, b = mix(l, r, smooth(.05, .8, g)), mix(y, t, smooth(0, .4, g)), mix(y, b, smooth(.3, 1, g))
        c = min(18, (r - l) / 2, (b - t) / 2); d = min(12, (y - t) / 2, L.left - l)
        p = (Ruler(-60, t).line(l + c, t, 14).line(r - c, t, 22).arc(c, -90, 0).line(r, b - c, 16).arc(c, 0, 90).line(l + c, b, 22).arc(c, 90, 180).line(l, t + c, 14).arc(c, 180, 270)
             .arc(c, 270, 180).line(l, y - d, 4).arc(d, 180, 90))
        return p.line(L.left, y, s.PRE - (len(p.p) - 1) // 3).p

    def flat(s, shift, y):
        """Every part lying straight, in the places the sentence is spoken from."""
        L = s.L; a = L.w / 2 - shift; x = s.to_x - shift; out = [straight(a - s.half, a + s.half, y, s.PRE)] + [[(q[0] - shift, q[1]) for q in w.flat(y)] for w in s.said]
        for n in (s.TOT, s.TURN, s.ANS): out.append(straight(x, x + n * 9, y, n)); x += n * 9
        return out

    def ends(s, p): return chain([[(min(p[0][0], 0) - 900, p[0][1])], p, [(max(p[-1][0], s.L.w) + 900, p[-1][1])]])

    def voice(s, t, i, seed=0): return sin(i * 1.25 + t * 17 + seed) * .62 + sin(i * 2.2 - t * 23 + seed * 2) * .38

    def camera(s, t):
        L = s.L; x = s.from_x + (t - CALLER) * s.speed - L.now; x = max(x, 0) + 60 * log(1 + exp(-abs(x) / 60))  # eases away from a standing start
        return min(x, s.to_x + 40 - L.w)

    def leave(s, w, p, c):
        """Words go out the way they came in: near the left edge each letter lets go of its shape and is plain line again."""
        L = s.L; v = min(1, (s.to_x + 40 - L.w - c) / 150); a, b = mix(22, 4, v), mix(28, L.exit, v)  # at rest the edge falls between two words
        return blend(p, through([(x - c, L.line) for x in w.x]), [1 - smooth(a, b, x - c) for x in w.x]) if w.x[0] - c < b else p

    def at(s, t):
        L, half = s.L, sum(BACK) / 2
        if t < CALLER - .4 or t >= half: return s.ends(chain(s.telephone(t, half)))
        if t >= BACK[0]:  # the finished order is pulled out of the line again
            if not hasattr(s, "done"): s.done = Taut(chain(s.ordered(BACK[0] - 1e-6)))
            return s.ends(s.done.at(smooth(-.15, 1, (t - BACK[0]) / (half - BACK[0])), L.table))
        if t < FOLD[1]:
            # The caller: sound arrives on the right and settles into writing.
            c = s.camera(t); now = s.flat(c, L.line)
            now[1:9] = [s.leave(w, [(x - c, y) for x, y in w.at(t, CALLER + (w.x[0] - s.from_x) / s.speed, s.speed, 92 * L.say)], c) for w in s.said]
            if t < FOLD[0]: return s.ends(chain(now))
            # The sentence folds into the order: rows part first, then slide into place.
            a, b, T = chain(now), chain(s.ordered(t)), (t - FOLD[0]) / (FOLD[1] - FOLD[0]); n = (len(a) - 1) // 3; f = [.16 * max(0, i - s.PRE) / (n - s.PRE) for i in range(n + 1)]
            v = [smooth(q / 2, .55 + q, T) for q in f]; p = blend(a, b, [smooth(.2 + q, .84 + q, T) for q in f], v)
            for w, row in ((0, 0), (1, 0), (2, 0), (4, 1), (5, 1)):  # and the words that had left come back in from the edge as plain line
                i, j = s.start[w + 1] - 1, s.start[w + 2] - 1
                if a[3 * i][0] > 0: continue
                for k in range(3 * i, 3 * j - 2): y = mix(L.line, L.rows[row], v[(k + 1) // 3]); p[k] = p[k][0], y + (p[k][1] - y) * smooth(4, min(L.exit, L.left - 4), p[(k + 1) // 3 * 3][0])
            return s.ends(p)
        return s.ends(chain(s.ordered(t)))

    def telephone(s, t, half):
        L = s.L; cx, cy = L.w / 2, L.table - 150 * L.phone
        if t < half: u = smooth(PICKUP + .12, PICKUP + .9, t); y = L.line; up = 34 * smooth(PICKUP - .05, PICKUP + .3, t) * (1 - u)
        else: u = 1 - smooth(0, 1.1, (t - half) / (BACK[1] - half)); y = L.table; up = 0
        p = s.phone.at(u, y); ring = during(RINGS, t); a, up = ring * bell(t) * .035, up + ring * (3 + 3 * abs(bell(t)))
        if a or up: p = [(x - (q - cy) * a * k, q + (x - cx) * a * k - up * k) for j, (x, q) in enumerate(p) for k in (s.lift[(j + 1) // 3],)]
        loud = smooth(NOTICE[0] - .2, NOTICE[0] + .2, t) * (1 - smooth(NOTICE[1] - .2, NOTICE[1] + .2, t)) * (.42 + .58 * abs(sin(t * 7.3) * sin(t * 3.1 + 1)))
        if loud: p = shake(p, [loud * 137 * L.say * exp(-((i / s.PRE - .5) / .23) ** 2) * s.voice(t, i) for i in range(s.PRE + 1)])
        rest = s.flat(0, mix(L.table, y, smooth(.35, 1, u)))
        return [p] + rest[1:]

    def ordered(s, t):
        L = s.L; rows = list(s.rows); y = L.rows[3]
        # Usta reads it back: each word is voiced again, and the total is spoken into place.
        for k, t0, t1 in s.reading():
            v = smooth(t0 - .06, t0 + .08, t) * (1 - smooth(t1 - .08, t1 + .12, t))
            if v: n = (len(rows[k]) - 1) // 3; rows[k] = shake(rows[k], [v * 12 * L.small * s.voice(t, i, k) * smooth(0, .15, i / n) * smooth(0, .15, 1 - i / n) for i in range(n + 1)])
        total = chain([s.gap, s.sum.at(t, TOTAL, 150, 18, .1)])
        # The caller says yes. After that each shape closes to the line before the next one opens.
        A = s.yes.at(t, YES - .5, 420, 22, .25)
        for old, new, (a, b) in ((s.yes.shape, s.pill, BUTTON), (s.pill, s.tick, TICK)):
            if t > a: u = (t - a) / (b - a); c, m, o = 1 - smooth(0, .45, u), smooth(.25, .7, u), smooth(.5, 1, u); A = [(mix(p[0], q[0], m), y + (p[1] - y) * c + (q[1] - y) * o) for p, q in zip(old, new)]
        press = smooth(TAP - .12, TAP, t) * (1 - smooth(TAP + .1, TAP + .25, t))
        if press: A = [(s.cx + (p[0] - s.cx) * (1 - .035 * press), y + (p[1] - y) * (1 - .09 * press)) for p in A]
        out = [s.frame(max(0, min(1, (t - CARD[0]) / (CARD[1] - CARD[0]))))] + rows + [total, s.last, A]
        # It rings in the kitchen the way the phone rang.
        q = during(TABLET, t) * bell(t); cy = (L.rows[0] + y) / 2; l, r = L.left - 60, L.right + 60
        return [[(p[0] - (p[1] - cy) * q * .009 + 1.6 * q, p[1] + (p[0] - s.cx) * q * .009) if l < p[0] < r else p for p in part] for part in out] if q else out

    def reading(s):
        t = READ
        for w, d in (("two", .34), ("lamb", .36), ("wraps", .46), ("a", .34), ("baklava", .72), ("ada", .5)):
            yield SAID.index(w), t, t + d
            t += d + (.18 if w in ("wraps", "baklava") else .02)

    def orange(s, t, p):
        """The stretch of line that is Usta speaking, from one knot to another."""
        k = p[::3]; w = s.L.w; a, b = NOTICE; at_x = lambda x: next((i for i, q in enumerate(k) if q[0] >= x), len(k) - 1)
        if a - .5 < t < b + .8: return at_x(mix(0, w, smooth(b + .1, b + .7, t)) - 6) if t > b + .1 else 0, at_x(mix(-6, w + 6, smooth(a - .45, a + .1, t)))
        if READ - .1 < t < YES + .8:
            i = j = s.start[1]
            for n, t0, t1 in s.reading():
                u, v = s.start[n + 1], s.start[n + 2] - 1
                if t > t0 - .16: j = mix(j, u, smooth(t0 - .16, t0, t)) if t < t0 else mix(u, v, min(1, (t - t0) / (t1 - t0)))
            if t > TOTAL - .1: j = mix(j, s.start[10] - 1, min(1, (t - TOTAL + .1) / .8))
            return mix(i, j, smooth(YES - .1, YES + .7, t)), j
        return 0, 0


# ------------------------------------------------------------------ writing it down
TICKS = 32  # moments a second that a keyframe can fall on


def curve(p):
    """A shape as path data in half pixels: one curve command, relative steps."""
    q = [(round(x * 2), round(y * 2)) for x, y in p]; o = [f"m{q[0][0]} {q[0][1]}c"]
    for j in range(1, len(q)):
        b = q[(j - 1) // 3 * 3]
        for v in (q[j][0] - b[0], q[j][1] - b[1]): o.append(f"-{-v}" if v < 0 else f" {v}")
    return "".join(o).replace("c ", "c")


def along(p):
    """How long the line is up to each knot."""
    s = [0]
    for i in range(0, len(p) - 1, 3):
        a, b, c, d = p[i:i + 4]; q, n = a, 0
        for m in (.2, .4, .6, .8, 1): u = 1 - m; r = [u ** 3 * a[j] + 3 * u * u * m * b[j] + 3 * u * m * m * c[j] + m ** 3 * d[j] for j in (0, 1)]; n += hypot(r[0] - q[0], r[1] - q[1]); q = r
        s.append(s[-1] + n)
    return s


def beat(t):
    """Sound is drawn on a steady beat and bells on every stroke. Anything else gets a keyframe only when it needs one."""
    if any(a <= t <= b for a, b in RINGS + TABLET): return 2
    return 3 if any(a <= t <= b for a, b in ((NOTICE[0] - .2, NOTICE[1] + .2), (CALLER - .4, SPOKEN + .8), (READ - .1, TOTAL + 1.1), (YES - .6, YES + .9))) else 0


def keyframes(f, w, tol=.6):
    """The fewest frames that keep every point in place when the browser moves in straight lines between them."""
    def fits(a, b):
        for m in range(a + 1, b):
            if beat(m / TICKS): return False
            u = (m - a) / (b - a)
            for p, q, r in zip(f[a], f[b], f[m]):
                if abs(mix(p[1], q[1], u) - r[1]) > tol or abs(mix(p[0], q[0], u) - r[0]) > tol and -40 < r[0] < w + 40: return False
        return True
    keep, a, n = [0], 0, len(f)
    while a < n - 1:
        k = beat(a / TICKS); b = a + (k - a % k if k else 1)
        while not k and b < n - 1 and b - a < 90 and fits(a, b + 1): b += 1
        a = min(b, n - 1); keep.append(a)
    return keep


def animate(what, times, values): return f'<animate attributeName="{what}" dur="{END}s" repeatCount="indefinite" keyTimes="{";".join(f"{t / END:.5f}".rstrip("0").rstrip(".") for t in times)}" values="{";".join(values)}"/>'


def fade(*pts):
    pts = [(0, pts[0][1])] + list(pts) + [(END, pts[-1][1])]; return animate("opacity", [t for t, _ in pts], [f"{v:g}" for _, v in pts])


STYLE = """svg{--ink:#1f2328;--usta:#c8481c;--card:#fff;--dim:#59636e;--sh:.13}@media(prefers-color-scheme:dark){svg{--ink:#f0f6fc;--usta:#ff8a5c;--card:#151b23;--dim:#9198a1;--sh:.6}}
use{fill:none;stroke-linejoin:round}.k{stroke:var(--ink)}.u{stroke:var(--usta)}
text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif;fill:var(--ink)}.o{fill:var(--usta)}.d{fill:var(--dim)}.b{font-weight:600}"""


def draw(L, still):
    C = Call(L); f, y4, (l, r, t, b) = L.font, L.rows[3], C.box; T, usta, tap, move = [], "", "", ""
    seen = "" if still else fade((CARD[1] - .35, 0), (CARD[1] + .1, 1), (BACK[0], 1), (BACK[0] + .3, 0)); o = int(still)
    def text(cls, x, y, words, *pts, mid=True): T.append(f'<text class="{cls}" x="{x:g}" y="{y:g}"{" text-anchor=\"middle\"" if mid else ""} opacity="0">{words}{fade(*pts)}</text>')
    if still:
        p = C.at(TICK[1] + .3); info = "still"
        if L is WIDE:  # the whole call at once: a voice comes in and the order is accepted
            k = 80; p = shake(chain([straight(-60, l + 18, t, k), p[3 * 16:]]), [24 * abs(sin(pi * min(1, i / k))) ** 1.5 * C.voice(1.1, i) for i in range(k + 1)] + [0] * (len(p[3 * 16:]) // 3 + 1))
    else:
        times = [i / TICKS for i in range(int(END * TICKS) + 1)]; fr = [C.at(q) for q in times[:-1]]; fr.append(fr[0]); assert len({len(q) for q in fr}) == 1  # one line, the same points throughout
        ks = keyframes(fr, L.w); p = fr[0]; move = animate("d", [times[k] for k in ks], [curve(fr[k]) for k in ks]); info = f"{len(p)} points, {len(ks)} keyframes"; dash = []
        for q, z in zip(times, fr):
            i, j = C.orange(q, z); g = (0, 0)
            if j > i: s = along(z); at = lambda v: mix(s[int(v)], s[min(len(s) - 1, int(v) + 1)], v % 1) / s[-1] * 1000; g = round(at(i), 1), round(at(j) - at(i), 1)
            dash.append(g)
        dk = [k for k in range(len(times)) if k in (0, len(times) - 1) or not dash[k - 1] == dash[k] == dash[k + 1]]
        usta = (f'<use href="#l" class="u" stroke-width="{2 * L.stroke}" stroke-dasharray="0 0 0 2000" opacity="0">{animate("stroke-dasharray", [times[k] for k in dk], [f"0 {dash[k][0]:g} {dash[k][1]:g} 2000" for k in dk])}'
                f'{fade((PICKUP, 0), (PICKUP + .01, 1), (CALLER, 1), (CALLER + .01, 0), (READ - .1, 0), (READ, 1), (YES + .8, 1), (YES + .81, 0))}</use>')
        n = len(L.notice); a, z = NOTICE
        for i, words in enumerate(L.notice): text("o", L.w / 2, L.line + L.below + round(i * f * 1.45), words, (a + (z - a) * i / n, 0), (a + (z - a) * i / n + .35, 1), (z + .5, 1), (z + .9, 0))
        text("o", L.left + 2, y4 - 12, "Is that right?", (ASK, 0), (ASK + .25, 1), (YES + 1.3, 1), (YES + 1.6, 0), mid=False)
        text("b", C.cx, round(y4 + f * .36, 1), "Accept", (BUTTON[1] - .15, 0), (BUTTON[1] + .15, 1), (TICK[0], 1), (TICK[0] + .15, 0))
        a = TAP; tap = (f'<circle cx="{C.cx + L.tap:g}" cy="{y4 + 4}" r="17" style="fill:var(--ink)" opacity="0">{fade((a - .55, 0), (a - .3, .16), (a - .02, .16), (a, .34), (a + .16, .34), (a + .45, 0))}'
                        f'{animate("r", [0, a - .55, a - .12, a, a + .16, a + .45, END], "26 26 20 15 15 30 30".split())}</circle>')
    T.append(f'<text class="d" x="{l + 4:g}" y="{t - 11:.0f}" opacity="{o}">Kitchen tablet{seen}</text>')
    size = f'width="{r - l:g}" height="{b - t:.0f}" rx="18"'
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{L.w}" height="{L.h}" viewBox="0 0 {L.w} {L.h}" font-size="{f}"><title>One phone call to a restaurant, drawn with one line</title><style>{STYLE}</style>'
           f'<defs><path id="l" pathLength="1000" d="{curve(p)}">{move}</path><filter id="s" x="-20%" y="-20%" width="140%" height="150%"><feGaussianBlur stdDeviation="14"/></filter></defs>'
           f'<g opacity="{o}"><rect x="{l:g}" y="{t + 12:.0f}" {size} filter="url(#s)" style="opacity:var(--sh)"/><rect x="{l:g}" y="{t:.0f}" {size} style="fill:var(--card)"/>{seen}</g>'
           f'<g transform="scale(.5)"><use href="#l" class="k" stroke-width="{2 * L.stroke}"/>{usta}</g>{"".join(T)}{tap}</svg>')
    name = f'call{L.name}{"-still" if still else ""}.svg'; out = os.path.join(HERE, "..", "assets", name); os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as h: h.write(svg)
    print(f"{name}: {len(svg.encode()) // 1024} KB, {info}")


if __name__ == "__main__":
    for L in (WIDE, NARROW):
        for still in (False, True): draw(L, still)
