"""64-Maze Blitz solver: bidirectional BFS, two engines chosen per maze.

Both engines search from S and E at once, always expanding the side whose
frontier is smaller (ties toward the shallower side).  That makes
unreachable-pocket tests finish as soon as the pocket side is exhausted and
roughly halves the explored area elsewhere.  The first time an expansion
lands on a cell the other side has already visited, the answer is exactly
dist_a + dist_b + 1: before that moment the two visited sets are disjoint,
which proves no shorter path exists.

Engine choice is by free-cell fraction, measured on synthetic mazes shaped
like the hidden tests:

* Open / random / rooms / cave mazes (free fraction > 0.56) use a packed
  bitset engine: the whole grid is one Python int with a padding bit per
  row, so a BFS layer is a few C-speed shifts/ORs/ANDs on that int.
* Corridor mazes (serpentine, perfect/braided, very dense random) have a
  frontier of a cell or two for thousands of layers; there a per-cell
  bidirectional BFS over a flat bytearray state grid wins, with a walk mode
  that follows a single-cell frontier down a corridor without layer
  bookkeeping.  The packed engine also hands over to it if both frontiers
  are still tiny after 48 expansions (spirals), and near-wall-less mazes
  first get a capped pocket check from S and E.

Reads the single file in /input/<id>.in and writes /output/<id>.out.
"""

import os

# '.'/'S'/'E' -> '1', everything else -> '0': a joined maze translates into a
# binary string that int(..., 2) parses directly into the packed grid.
_TABLE_BIN = bytes(49 if i in (46, 83, 69) else 48 for i in range(256))
# Same mapping to raw bytes 1/0 for the per-cell state grid.
_TABLE_01 = bytes(1 if i in (46, 83, 69) else 0 for i in range(256))


def _packed(rows, joined, R, C):
    """Bidirectional bitset BFS on one big int (stride C+1, padding bit).

    If after 48 expansions both frontiers are still at most 8 cells wide,
    this is a narrow-corridor maze (e.g. a spiral) where per-layer big-int
    work on the whole grid loses to per-cell BFS, so restart with _cells.
    The criterion was tuned on synthetic hidden-like shapes.
    """
    raw = b"0".join(rows[::-1])
    free = int(raw.translate(_TABLE_BIN), 2)
    stride = C + 1
    # Position in raw: row counted from the bottom, then column.
    sp = raw.find(83)  # 'S'
    ep = raw.find(69)  # 'E'
    sr = R - 1 - sp // stride
    sc = sp % stride
    er = R - 1 - ep // stride
    ec = ep % stride
    s_bit = 1 << (sr * stride + (C - 1 - sc))
    e_bit = 1 << (er * stride + (C - 1 - ec))
    avail_a = free ^ s_bit
    avail_b = free ^ e_bit
    fa, fb = s_bit, e_bit
    da = db = 0
    ca = cb = 1
    while True:
        if da + db == 48 and ca <= 8 and cb <= 8 and R * C >= 4096:
            return _cells(joined, R, C)
        if ca < cb or (ca == cb and da <= db):
            cand = ((fa << 1) | (fa >> 1) | (fa << stride) | (fa >> stride)) & avail_a
            if cand & ~avail_b:
                return da + db + 1
            if not cand:
                return -1
            avail_a ^= cand
            fa = cand
            ca = cand.bit_count()
            da += 1
        else:
            cand = ((fb << 1) | (fb >> 1) | (fb << stride) | (fb >> stride)) & avail_b
            if cand & ~avail_a:
                return da + db + 1
            if not cand:
                return -1
            avail_b ^= cand
            fb = cand
            cb = cand.bit_count()
            db += 1


def _cells(joined, R, C):
    """Bidirectional per-cell BFS on a flat state bytearray.

    State: 0 wall/padding, 1 free unvisited, 2 visited by A, 3 visited by B.
    A cell is never marked by both sides: stepping onto the other side's
    mark is exactly the meeting detection.
    """
    W = C + 1
    sp = joined.find(83)
    ep = joined.find(69)
    state = bytearray(W + len(joined) + W)
    state[W:W + len(joined)] = joined.translate(_TABLE_01)
    s = W + sp
    e = W + ep
    state[s] = 2
    state[e] = 3
    front = [[s], [e]]
    dist = [0, 0]
    st = state
    while True:
        if len(front[0]) != len(front[1]):
            side = 0 if len(front[0]) < len(front[1]) else 1
        else:
            side = 0 if dist[0] <= dist[1] else 1
        mark = side + 2
        other = 5 - mark
        frontier = front[side]

        if len(frontier) == 1:
            # Walk mode: follow the single frontier cell while it has
            # exactly one unvisited neighbour (a corridor).  The invariant
            # "all cells within dist[side] are visited, frontier is the
            # unique cell at that distance" is preserved each step.
            p = frontier[0]
            d = dist[side]
            steps = 0
            while True:
                new = -1
                extra = None
                q = p - 1
                v = st[q]
                if v == 1:
                    st[q] = mark
                    new = q
                elif v == other:
                    return d + dist[1 - side] + 1
                q = p + 1
                v = st[q]
                if v == 1:
                    st[q] = mark
                    if new < 0:
                        new = q
                    elif extra is None:
                        extra = [new, q]
                    else:
                        extra.append(q)
                elif v == other:
                    return d + dist[1 - side] + 1
                q = p - W
                v = st[q]
                if v == 1:
                    st[q] = mark
                    if new < 0:
                        new = q
                    elif extra is None:
                        extra = [new, q]
                    else:
                        extra.append(q)
                elif v == other:
                    return d + dist[1 - side] + 1
                q = p + W
                v = st[q]
                if v == 1:
                    st[q] = mark
                    if new < 0:
                        new = q
                    elif extra is None:
                        extra = [new, q]
                    else:
                        extra.append(q)
                elif v == other:
                    return d + dist[1 - side] + 1
                d += 1
                if extra is not None:
                    front[side] = extra
                    dist[side] = d
                    break
                if new < 0:
                    return -1
                steps += 1
                if steps >= 128:
                    # Re-evaluate side choice periodically: the other side
                    # may be about to meet this territory from elsewhere.
                    front[side] = [new]
                    dist[side] = d
                    break
                p = new
            continue

        nxt = []
        ap = nxt.append
        for p in frontier:
            q = p - 1
            v = st[q]
            if v == 1:
                st[q] = mark
                ap(q)
            elif v == other:
                return dist[0] + dist[1] + 1
            q = p + 1
            v = st[q]
            if v == 1:
                st[q] = mark
                ap(q)
            elif v == other:
                return dist[0] + dist[1] + 1
            q = p - W
            v = st[q]
            if v == 1:
                st[q] = mark
                ap(q)
            elif v == other:
                return dist[0] + dist[1] + 1
            q = p + W
            v = st[q]
            if v == 1:
                st[q] = mark
                ap(q)
            elif v == other:
                return dist[0] + dist[1] + 1
        if not nxt:
            return -1
        front[side] = nxt
        dist[side] += 1


def _pocket(joined, R, C):
    """Tiny BFS from S (then E) for near-wall-less mazes.

    Returns the answer if S or E sits in a component of at most 128 cells
    (the unreachable-pocket shape: proving that directly avoids parsing the
    whole grid into a big int), else None to fall through to an engine.
    """
    W = C + 1
    grid = b"\x00" * W + joined + b"\x00" * W
    s = W + joined.find(83)
    e = W + joined.find(69)
    for start, target in ((s, e), (e, s)):
        seen = {start}
        frontier = [start]
        dist = 0
        while frontier:
            nxt = []
            for p in frontier:
                for q in (p - 1, p + 1, p - W, p + W):
                    if q == target:
                        return dist + 1
                    if grid[q] not in (0, 35) and q not in seen:
                        seen.add(q)
                        nxt.append(q)
            if len(seen) > 128:
                break
            frontier = nxt
            dist += 1
        else:
            return -1
    return None


def _solve_one(rows, R, C):
    joined = b"\x00".join(rows)
    walls = joined.count(35)  # '#'
    if walls * 50 < R * C and R * C >= 4096:
        ans = _pocket(joined, R, C)
        if ans is not None:
            return ans
    if R * C - walls <= 0.56 * R * C:
        return _cells(joined, R, C)
    return _packed(rows, joined, R, C)


def solve(data):
    """Solve a whole input file's bytes, returning the output bytes."""
    tokens = data.split()
    if not tokens:
        return b""
    t = int(tokens[0])
    idx = 1
    out = []
    for _ in range(t):
        r = int(tokens[idx])
        c = int(tokens[idx + 1])
        idx += 2
        rows = tokens[idx:idx + r]
        idx += r
        out.append(str(_solve_one(rows, r, c)))
    return ("\n".join(out) + "\n").encode()


def main():
    name = os.listdir("/input")[0]
    with open("/input/" + name, "rb") as fh:
        data = fh.read()
    result = solve(data)
    os.makedirs("/output", exist_ok=True)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open("/output/" + out_name, "wb") as fh:
        fh.write(result)


if __name__ == "__main__":
    main()
