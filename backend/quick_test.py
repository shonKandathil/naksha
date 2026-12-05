import random
import time

from graph import load_graph
from algorithms import find_route

t0 = time.time()
G = load_graph()
print(f"Loaded {len(G['nodes'])} stops in {time.time() - t0:.1f}s")

random.seed(7)
stops = [s for s in G["nodes"] if s in G["adj"]]
ok = fail = 0
for _ in range(60):
    a, b = random.sample(stops, 2)
    try:
        r = {m: find_route(G, a, b, m) for m in ("stops", "time", "transfers")}
    except ValueError:          # no path between these two (normal for disconnected data)
        fail += 1
        continue
    ok += 1
    # rules that must be true for ANY correct data:
    assert r["transfers"]["transfers"] <= r["time"]["transfers"], (a, b)
    assert r["transfers"]["transfers"] <= r["stops"]["transfers"], (a, b)
    assert r["time"]["total_distance_km"] <= r["transfers"]["total_distance_km"] + 0.01, (a, b)
    assert r["time"]["total_distance_km"] <= r["stops"]["total_distance_km"] + 0.01, (a, b)
    assert r["stops"]["num_stops"] <= r["time"]["num_stops"], (a, b)
    assert r["stops"]["num_stops"] <= r["transfers"]["num_stops"], (a, b)

print(f"{ok} random pairs checked, {fail} had no route")
a, b = random.sample(stops, 2)
for m in ("stops", "time", "transfers"):
    try:
        r = find_route(G, a, b, m)
    except ValueError as e:
        print(a, "->", b, "|", e)
        break
    print(f"\n{a} -> {b} [{m}]: {r['total_distance_km']} km, {r['transfers']} transfers, {r['num_stops']} stops")
    for leg in r["legs"]:
        print(f"   bus {leg['route']}: {leg['stops'][0]['name']} -> {leg['stops'][-1]['name']} ({leg['distance_km']} km)")
print("All checks passed")
