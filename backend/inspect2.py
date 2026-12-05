import json
from collections import Counter

with open("graph_bmtc.json", encoding="utf-8") as f:
    data = json.load(f)

print("Top-level keys:", list(data.keys()))
for k, v in data.items():
    if k not in ("Nodes", "edges"):
        print(f"  {k!r} -> type {type(v).__name__}, preview: {str(v)[:150]}")

print("\nFirst 3 nodes:", data["Nodes"][:3])

print("\nFirst 3 edges (full):")
for e in data["edges"][:3]:
    print(" ", e)

keys = Counter()
for e in data["edges"]:
    keys.update(e.keys())
print("\nEdge keys and how many edges have each:", dict(keys))

dist = [e["distance"] for e in data["edges"] if isinstance(e.get("distance"), (int, float))]
if dist:
    print("Distance min/max:", min(dist), max(dist))

nodes = set(data["Nodes"])
missing = {e["from"] for e in data["edges"] if e["from"] not in nodes} | \
          {e["to"] for e in data["edges"] if e["to"] not in nodes}
print("Edge stops not listed in Nodes:", len(missing))