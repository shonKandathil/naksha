import json
from collections import Counter

with open("graph_bmtc.json", encoding="utf-8") as f:
    d = json.load(f)

nodes, edges, coords = d["Nodes"], d["edges"], d["coords"]
print("stops:", len(nodes), "| edges:", len(edges), "| stops with coords:", len(coords))

no_coord = [n for n in nodes if n not in coords]
print("stops WITHOUT coordinates:", len(no_coord), no_coord[:5])

used = {e["from"] for e in edges} | {e["to"] for e in edges}
print("stops with no edge at all:", len([n for n in nodes if n not in used]))

pairs = {(e["from"], e["to"]) for e in edges}
rev = sum(1 for p in pairs if (p[1], p[0]) in pairs)
print(f"edges whose reverse also exists: {rev}/{len(pairs)}  (backend adds both directions anyway)")
print("duplicate (from,to) edges:", len(edges) - len(pairs))

raw_buses = {b for e in edges for b in e["buses"]}
clean = {b.split()[0].rstrip(".") for b in raw_buses if b.split()}
print("bus names in file:", len(raw_buses), "| after merging variants:", len(clean))
print("edges with empty bus list:", sum(1 for e in edges if not e["buses"]))
print("edges with distance 0:", sum(1 for e in edges if e["distance"] == 0))

# connected pieces (a route between two pieces can never exist)
adj = {}
for e in edges:
    adj.setdefault(e["from"], set()).add(e["to"])
    adj.setdefault(e["to"], set()).add(e["from"])
seen, sizes = set(), []
for s in adj:
    if s in seen: continue
    stack, size = [s], 0
    seen.add(s)
    while stack:
        u = stack.pop(); size += 1
        for v in adj[u]:
            if v not in seen: seen.add(v); stack.append(v)
    sizes.append(size)
sizes.sort(reverse=True)
print("connected pieces:", len(sizes), "| biggest sizes:", sizes[:5])
