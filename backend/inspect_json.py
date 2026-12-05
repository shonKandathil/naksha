import json
import sys

fname = sys.argv[1] if len(sys.argv) > 1 else "graph.json"
with open(fname, encoding="utf-8") as f:
    data = json.load(f)

print("File:", fname)
print("Top-level type:", type(data).__name__)

def show(obj, name="root", depth=0):
    pad = "  " * depth
    if isinstance(obj, dict):
        print(f"{pad}{name}: dict with {len(obj)} keys")
        if depth < 3:
            for k in list(obj)[:3]:
                show(obj[k], repr(k), depth + 1)
    elif isinstance(obj, list):
        print(f"{pad}{name}: list with {len(obj)} items")
        if obj and depth < 3:
            show(obj[0], "item[0]", depth + 1)
    else:
        print(f"{pad}{name}: {repr(obj)[:80]}")

show(data)