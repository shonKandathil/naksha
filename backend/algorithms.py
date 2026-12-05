import heapq
from collections import deque
from itertools import count

INF = float("inf")


def _stop_path(parent, dst):
    path, n = [], dst
    while n is not None:
        path.append(n)
        n = parent[n]
    path.reverse()
    return path


# ---------- 1. fewest stops: BFS ----------
def bfs(G, src, dst):
    adj = G["adj"]
    parent = {src: None}
    q = deque([src])
    while q:
        u = q.popleft()
        if u == dst:
            break
        for v, d, b in adj[u]:
            if v not in parent:
                parent[v] = u
                q.append(v)
    return _stop_path(parent, dst) if dst in parent else None


# ---------- 2. shortest distance: Dijkstra ----------
def dijkstra(G, src, dst):
    adj = G["adj"]
    dist, parent = {src: 0.0}, {src: None}
    heap = [(0.0, src)]
    while heap:
        du, u = heapq.heappop(heap)
        if du > dist.get(u, INF):
            continue
        if u == dst:
            break
        for v, d, b in adj[u]:
            nd = du + d
            if nd < dist.get(v, INF):
                dist[v] = nd
                parent[v] = u
                heapq.heappush(heap, (nd, v))
    return _stop_path(parent, dst) if dst in parent else None


# ---------- 3. fewest transfers: Dijkstra on boarding graph ----------
# nodes: ("S", stop)        = standing at a stop
#        ("B", stop, bus)   = sitting on a bus
# edges: S -> B  board  (cost: +1 boarding)
#        B -> S  alight (cost: 0)
#        B -> B  ride to next stop on same bus (cost: +km)
# cost = (boardings, km): fewest boardings first, then shortest km.
# transfers = boardings - 1
def min_transfers(G, src, dst):
    bus_adj, bus_at = G["bus_adj"], G["bus_at"]
    start, goal = ("S", src), ("S", dst)
    best = {start: (0, 0.0)}
    parent = {start: None}
    tie = count()
    heap = [((0, 0.0), next(tie), start)]

    def relax(node, cost, prev):
        if cost < best.get(node, (INF, INF)):
            best[node] = cost
            parent[node] = prev
            heapq.heappush(heap, (cost, next(tie), node))

    while heap:
        cost, _, node = heapq.heappop(heap)
        if cost > best.get(node, (INF, INF)):
            continue
        if node == goal:
            break
        if node[0] == "S":
            u = node[1]
            for b in bus_at.get(u, ()):
                relax(("B", u, b), (cost[0] + 1, cost[1]), node)
        else:
            _, u, b = node
            relax(("S", u), cost, node)
            for v, d in bus_adj.get((u, b), ()):
                relax(("B", v, b), (cost[0], cost[1] + d), node)

    if goal not in parent:
        return None
    nodes, n = [], goal
    while n is not None:
        nodes.append(n)
        n = parent[n]
    nodes.reverse()
    pairs = [(src, None)]
    for a, b in zip(nodes, nodes[1:]):
        if a[0] == "B" and b[0] == "B":      # a ride step
            pairs.append((b[1], b[2]))
    return pairs


# ---------- give a plain stop path its buses (fewest changes along that path) ----------
def assign_buses(G, stops):
    ebus = G["ebus"]
    pairs = [(stops[0], None)]
    hops = len(stops) - 1
    i = 0
    while i < hops:
        common = set(ebus[(stops[i], stops[i + 1])])
        j = i + 1
        while j < hops:
            nxt = common & ebus[(stops[j], stops[j + 1])]
            if not nxt:
                break
            common = nxt
            j += 1
        bus = sorted(common)[0]
        for k in range(i + 1, j + 1):
            pairs.append((stops[k], bus))
        i = j
    return pairs


# ---------- build the answer for the frontend ----------
def _stop_info(G, name):
    c = G["coords"].get(name)
    return {"id": name, "name": name,
            "lat": c[0] if c else None, "lon": c[1] if c else None}


def _make_legs(G, pairs):
    legs = []
    for i in range(1, len(pairs)):
        prev = pairs[i - 1][0]
        stop, bus = pairs[i]
        if not legs or legs[-1]["route"] != bus:
            legs.append({"route": bus, "distance_km": 0.0, "stops": [_stop_info(G, prev)]})
        legs[-1]["stops"].append(_stop_info(G, stop))
        legs[-1]["distance_km"] += G["edist"][(prev, stop)]
    for leg in legs:
        leg["distance_km"] = round(leg["distance_km"], 2)
    return legs


def find_route(G, source, dest, mode="transfers"):
    nodes = G["adj"]
    if source not in nodes and source not in G["nodes"]:
        raise ValueError(f"Unknown source stop: {source}")
    if dest not in nodes and dest not in G["nodes"]:
        raise ValueError(f"Unknown destination stop: {dest}")
    if source == dest:
        raise ValueError("Source and destination are the same")
    if mode not in ("stops", "time", "transfers"):
        raise ValueError("mode must be one of: stops, time, transfers")

    if mode == "transfers":
        pairs = min_transfers(G, source, dest)
    else:
        path = (bfs if mode == "stops" else dijkstra)(G, source, dest)
        pairs = assign_buses(G, path) if path else None
    if pairs is None:
        raise ValueError("No route found")

    legs = _make_legs(G, pairs)
    return {
        "mode": mode,
        "total_distance_km": round(sum(l["distance_km"] for l in legs), 2),
        "transfers": len(legs) - 1,
        "num_stops": len(pairs) - 1,
        "legs": legs,
    }
