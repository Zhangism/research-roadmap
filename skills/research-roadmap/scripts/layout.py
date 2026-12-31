"""Place the versions on a map that runs from left to right, with one horizontal track per line of work.

A version stands one column to the right of the last one it builds on. The path to the version in use keeps the middle
track. Every other line of work keeps a track of its own until it ends or joins another one. An edge over several
columns runs along a track that is reserved for it, so no edge ever passes through a version."""

from dataclasses import dataclass, field

from records import Records


@dataclass(eq=False)
class Track:
    start: int
    end: int
    nodes: list = field(default_factory=list)
    lane: int = 0


def columns(records: Records) -> dict:
    """The length of the longest way from a start to each version."""
    column = {}
    for vid in records.versions:
        stack = [vid]
        while stack:
            waiting = [p for p in records.parents(stack[-1]) if p not in column]
            if waiting:
                stack += waiting
            else:
                step = stack.pop()
                column[step] = 1 + max((column[p] for p in records.parents(step)), default=-1)
    return column


def _tracks(records: Records, column: dict) -> tuple[Track, list, dict]:
    """Split the versions into lines of work: the main path, and side lines that go on with their longest continuation."""
    main = records.main_path()
    order = sorted(records.versions, key=lambda v: column[v])
    reach = {}
    for vid in reversed(order):
        reach[vid] = 1 + max((reach[c] for c in order if vid in records.parents(c) and c not in main), default=0)
    middle = Track(0, column[main[-1]], main)
    tracks, of = [], {vid: middle for vid in main}
    for vid in order:
        if vid in of:
            continue
        tails = [p for p in records.parents(vid) if of[p] is not middle and of[p].nodes[-1] == p]
        rivals = lambda p: [c for c in order if c not in of and p in records.parents(c)]
        line = next((of[p] for p in tails if reach[vid] == max(reach[c] for c in rivals(p))), None)
        if line is None:
            line = Track(column[vid], column[vid])
            tracks.append(line)
        line.nodes.append(vid)
        line.end = column[vid]
        of[vid] = line
    return middle, tracks, of


def _edges(records: Records, column: dict, middle: Track, tracks: list, of: dict) -> list:
    """(parent, child, track): the track an edge runs along between their columns. Tracks grow to make room."""
    edges = []
    for child in records.versions:
        for parent in records.parents(child):
            near, far = column[parent] + 1, column[child] - 1
            source, target = of[parent], of[child]
            if near > far or source is target and source.nodes.index(child) == source.nodes.index(parent) + 1:
                edges.append((parent, child, target))
            elif source is not middle and source.nodes[-1] == parent:
                source.end = max(source.end, far)
                edges.append((parent, child, source))
            elif target is not middle and target.nodes[0] == child:
                target.start = min(target.start, near)
                edges.append((parent, child, target))
            else:
                extra = Track(near, far)
                tracks.append(extra)
                edges.append((parent, child, extra))
    return edges


def _segments(edges: list, column: dict, of: dict) -> list:
    """Every piece of an edge that changes tracks: (gap between columns, track it leaves, track it enters)."""
    pieces = []
    for parent, child, track in edges:
        first, last = column[parent], column[child] - 1
        if first == last:
            pieces.append((first, of[parent], of[child]))
        else:
            pieces += [(first, of[parent], track), (last, track, of[child])]
    return pieces


def _assign(tracks: list, pieces: list):
    """Give every track a lane: close to the lines it touches, with few crossings, never two tracks on one spot."""
    gaps, touching = {}, {}
    for piece in pieces:
        gaps.setdefault(piece[0], []).append(piece)
        for track in piece[1:]:
            touching.setdefault(id(track), []).append(piece)   # tracks are told apart by identity
    lanes = {}   # lane -> tracks on it; the middle lane 0 is taken

    def cost(track):
        """What the lines of this track add in length and crossings."""
        total = 0.2 * abs(track.lane)
        for piece in touching.get(id(track), ()):   # none for a start that nothing builds on
            _, a, b = piece
            total += abs(a.lane - b.lane)
            total += 1.5 * sum((a.lane - c.lane) * (b.lane - d.lane) < 0 for _, c, d in gaps[piece[0]])
        return total

    def move(track):
        """Put a track on the cheapest free lane, looking further out until there are some to choose from."""
        if track in lanes.get(track.lane, ()):
            lanes[track.lane].remove(track)
        options, distance = [], 0
        while len(options) < 8:
            distance += 1
            options += [lane for lane in (-distance, distance) if all(o.end < track.start or o.start > track.end for o in lanes.get(lane, ()))]
        if track.lane and track.lane not in options and all(o.end < track.start or o.start > track.end for o in lanes.get(track.lane, ())):
            options.append(track.lane)
        scores = {}
        for track.lane in options:
            scores[track.lane] = cost(track)
        track.lane = min(scores, key=scores.get)
        lanes.setdefault(track.lane, []).append(track)

    for _ in range(4):
        for track in sorted(tracks, key=lambda t: (t.start, t.start - t.end)):
            move(track)


def layout(records: Records) -> tuple[dict, list]:
    """version -> (column, lane) with lanes counted from the top, and (parent, child, lane of the run between them)."""
    column = columns(records)
    middle, tracks, of = _tracks(records, column)
    edges = _edges(records, column, middle, tracks, of)
    _assign(tracks, _segments(edges, column, of))
    used = sorted({0} | {t.lane for t in tracks})
    row = {lane: used.index(lane) for lane in used}
    return {v: (column[v], row[of[v].lane]) for v in records.versions}, [(p, c, row[t.lane]) for p, c, t in edges]
