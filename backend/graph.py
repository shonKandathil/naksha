import json
from collections import defaultdict
from pathlib import Path

DATA_FILE = "graph_bmtc.json"

# '114 KMT-D14G' and '114' are the same route number with different via-stops.
# True  = treat them as one bus (changing between them is NOT a transfer).
# False = treat every name in the file as a separate bus.
NORMALIZE_BUSES = True


def clean_bus(name):
    if not NORMALIZE_BUSES:
        return name
    parts = name.split()
    return parts[0].rstrip(".") if parts else name


def load_graph(path=None):
    path = path or Path(__file__).parent / DATA_FILE
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)

    coords = raw.get("coords", {})

    # buses run both ways, so store every edge in both directions
    merged = {}  # (u, v) -> [distance, set_of_buses]
    for e in raw["edges"]:
        u, v, d = e["from"], e["to"], e["distance"]
        buses = {clean_bus(b) for b in e["buses"]}
        for key in ((u, v), (v, u)):
            if key in merged:
                merged[key][0] = min(merged[key][0], d)
                merged[key][1] |= buses
            else:
                merged[key] = [d, set(buses)]

    adj = defaultdict(list)       # stop -> [(neighbour, km, frozenset(buses))]
    bus_adj = defaultdict(list)   # (stop, bus) -> [(next_stop, km)]
    bus_at = defaultdict(set)     # stop -> buses that stop there
    ebus, edist = {}, {}
    for (u, v), (d, buses) in merged.items():
        fb = frozenset(buses)
        adj[u].append((v, d, fb))
        ebus[(u, v)] = fb
        edist[(u, v)] = d
        for b in buses:
            bus_adj[(u, b)].append((v, d))
            bus_at[u].add(b)

    nodes = sorted(set(raw["Nodes"]) | set(adj.keys()))
    return {"nodes": nodes, "coords": coords, "adj": adj, "bus_adj": bus_adj,
            "bus_at": bus_at, "ebus": ebus, "edist": edist}
