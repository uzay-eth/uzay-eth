"""One-line lettering: every letter here can be written without lifting the pen.

A letter is a list of points on a grid where the baseline is 0 and a small letter
is 100 high. "|" is a sharp turn. Marks a pen would normally lift for, such as the
bar of the t, are drawn there and back along the same stroke.

A shape is a list of points for cubic curves: knot, handle, handle, knot, handle,
handle, knot ... so its length is always three times the number of pieces, plus one.
"""
from math import atan2, cos, hypot, pi, sin, sqrt

SLANT = .16

# name: (points, advance width, leaves the letter high?)
LETTERS = {
    "a": ("14,64 40,97 66,86 | 40,98 13,66 14,24 36,1 58,24 72,92 | 71,34 82,3 98,8", 104, 0),
    "b": ("24,66 45,140 42,184 30,193 19,172 16,100 16,40 32,2 57,14 66,54 54,88 | 60,74 78,70 94,78", 98, 1),
    "d": ("14,64 40,97 66,86 | 40,98 13,66 14,24 36,1 58,24 72,92 78,186 | 73,90 72,34 83,3 99,8", 105, 0),
    "e": ("20,24 50,56 52,86 34,99 13,72 14,26 38,0 64,12", 72, 0),
    "f": ("24,60 47,140 45,184 32,194 21,170 18,90 16,-40 22,-80 36,-84 41,-50 22,2 | 40,-1 58,10", 66, 0),
    "k": ("24,66 45,140 42,184 30,193 19,172 16,100 14,0 | 18,44 42,92 60,90 58,64 24,50 | 46,42 58,10 74,2 86,10", 90, 0),
    "l": ("24,66 45,140 42,184 30,193 19,172 16,100 17,34 31,2 48,10", 54, 0),
    "m": ("8,70 18,97 26,78 26,0 | 28,54 46,97 62,88 65,54 65,0 | 67,54 85,97 101,88 104,54 104,26 114,2 130,8", 136, 0),
    "n": ("8,70 18,97 26,78 26,0 | 28,54 46,97 63,88 66,54 66,26 76,2 92,8", 98, 0),
    "o": ("14,66 38,97 | 14,72 12,28 36,0 62,26 62,72 38,98 | 48,78 70,72 88,79", 90, 1),
    "p": ("16,98 | 15,30 13,-86 | 15,30 26,78 48,98 68,76 68,28 46,1 20,10 | 48,0 80,8", 88, 0),
    "r": ("18,108 | 26,90 46,86 | 46,34 57,3 74,8", 78, 0),
    "s": ("34,108 | 38,74 56,38 46,6 24,-1 8,14 | 26,-1 52,0 70,10", 76, 0),
    "t": ("25,160 | 25,108 | 54,108 | -2,108 | 25,108 | 24,34 36,2 54,8", 60, 0),
    "v": ("8,72 20,97 30,76 42,8 | 58,50 66,96 | 72,78 90,76", 96, 1),
    "w": ("14,98 | 13,30 28,1 48,24 54,96 | 54,30 70,1 90,28 94,96 | 100,78 118,76", 122, 1),
    "y": ("12,98 | 12,34 28,2 50,24 60,96 | 58,20 50,-70 32,-88 20,-66 44,-22 84,8", 90, 0),
    # figures stand on the line: the pen goes up, comes back the same way, and moves on
    "1": ("34,0 | 34,150 | 8,118 | 34,150 | 34,0 | 66,0", 66, 0),
    "2": ("8,0 | 42,52 66,104 54,143 28,146 8,116 | 28,146 54,143 66,104 42,52 8,0 | 78,0", 84, 0),
    "3": ("40,0 | 18,8 4,32 | 18,8 40,0 70,38 54,74 28,80 | 58,92 60,132 34,150 8,126 | 34,150 60,132 58,92 28,80 | 54,74 70,38 40,0 | 84,0", 88, 0),
    "$": ("38,0 | 38,174 | 38,-24 | 38,0 | 16,8 3,32 | 16,8 38,0 69,36 38,76 9,114 36,150 66,128 | 36,150 9,114 38,76 69,36 38,0 | 84,0", 90, 0),
}


def hobby(pts):
    """A smooth curve through the points (John Hobby's method, as in METAFONT), as cubic pieces."""
    n = len(pts) - 1
    if n == 0: return []
    d = [(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(n)]
    L = [hypot(*v) or 1e-6 for v in d]
    if n == 1:
        a, b = pts; return [(a, (a[0] + d[0][0] / 3, a[1] + d[0][1] / 3), (b[0] - d[0][0] / 3, b[1] - d[0][1] / 3), b)]
    psi = [0] * (n + 1)
    for i in range(1, n):
        psi[i] = atan2(d[i][1], d[i][0]) - atan2(d[i - 1][1], d[i - 1][0]); psi[i] = (psi[i] + pi) % (2 * pi) - pi
    A, B, C, D = [0] * (n + 1), [0] * (n + 1), [0] * (n + 1), [0] * (n + 1)
    B[0], C[0], D[0] = 1, 1, -psi[1]
    for i in range(1, n):
        A[i], B[i], C[i] = 1 / L[i - 1], 2 / L[i - 1] + 2 / L[i], 1 / L[i]
        D[i] = -(2 * psi[i] / L[i - 1] + psi[i + 1] / L[i])
    A[n], B[n], D[n] = 1, 1, 0
    for i in range(1, n + 1):
        m = A[i] / B[i - 1]; B[i] -= m * C[i - 1]; D[i] -= m * D[i - 1]
    th = [0] * (n + 1); th[n] = D[n] / B[n]
    for i in range(n - 1, -1, -1): th[i] = (D[i] - C[i] * th[i + 1]) / B[i]
    out = []
    for i in range(n):
        t, f, a = th[i], -psi[i + 1] - th[i + 1], atan2(d[i][1], d[i][0])
        k = lambda t, f: (2 + sqrt(2) * (sin(t) - sin(f) / 16) * (sin(f) - sin(t) / 16) * (cos(t) - cos(f))) / (3 * (1 + (sqrt(5) - 1) / 2 * cos(t) + (3 - sqrt(5)) / 2 * cos(f)))
        r, s = k(t, f) * L[i], k(f, t) * L[i]; p, q = pts[i], pts[i + 1]
        out.append((p, (p[0] + r * cos(a + t), p[1] + r * sin(a + t)), (q[0] - s * cos(a - f), q[1] - s * sin(a - f)), q))
    return out


def stroke(runs):
    """Runs of points as one shape, smooth inside each run and sharp where one meets the next."""
    out = [runs[0][0]]
    for run in runs:
        for _, b, c, d in hobby(run): out += [b, c, d]
    return out


def mid(a, b, u=.5): return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u


def split(s, n):
    """The same shape in exactly n pieces: the longest piece is halved until there are enough."""
    q = [tuple(s[i:i + 4]) for i in range(0, len(s) - 1, 3)]
    assert len(q) <= n, f"{len(q)} pieces will not fit in {n}"
    size = [hypot(p[3][0] - p[0][0], p[3][1] - p[0][1]) for p in q]
    while len(q) < n:
        i = max(range(len(q)), key=size.__getitem__); a, b, c, d = q[i]
        e, f, g = mid(a, b), mid(b, c), mid(c, d); h, k = mid(e, f), mid(f, g); m = mid(h, k)
        q[i:i + 1] = [(a, e, h, m), (m, k, g, d)]; size[i:i + 1] = [size[i] / 2] * 2
    return [q[0][0]] + [x for p in q for x in p[1:]]


def word(text, lead=34, tail=30):
    """A word standing on the line, from (0, 0) to (width, 0). Returns the shape and its width."""
    runs, run, x, high = [], [(0, 0)], lead, False
    for ch in text:
        pts, adv, up = LETTERS[ch]; fig = ch in "123$"
        if fig: run.append((x, 0)) if x > run[-1][0] else None
        for part in pts.split():
            if part == "|": runs.append(run); run = [run[-1]]; continue
            a, b = map(float, part.split(","))
            if (a + x, b) != run[-1]: run.append((a + x, b))
        x += adv; high = up
    if fig: run.append((x, 0))
    else:
        run.pop()  # the last letter runs out into the line instead of reaching for a next one
        run += [(x + 6, 58), (x + 34, 12), (x + 62, 0), (x + 74, 0)] if high else [(x + 4, 0), (x + 18, 0)]
        x = run[-1][0] + tail; runs.append(run); run = [run[-1], (x, 0)]
    runs.append(run)
    return stroke([[(a + b * SLANT, b) for a, b in r] for r in runs if len(r) > 1]), x
