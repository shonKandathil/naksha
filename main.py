import json
import heapq
from itertools import permutations

# 1. Load BMTC JSON file
with open("graph_bmtc.json", "r", encoding="utf-8") as file:
    data = json.load(file)

# 2. Make edges bidirectional (now including BMTC bus numbers)
graph = {node: {} for node in data["Nodes"]}
for edge in data["edges"]:
    u, v = edge["from"], edge["to"]
    metrics = {
        "distance": edge["distance"],
        "cost": edge["cost"],
        "buses": edge.get("buses", []),
    }
    graph[u][v] = metrics
    graph[v][u] = metrics


def bmtc_fare(total_km):
    """Calculate BMTC ordinary bus fare from total trip distance."""
    if total_km <= 2:  return 10
    if total_km <= 4:  return 18
    if total_km <= 6:  return 25
    if total_km <= 8:  return 30
    if total_km <= 10: return 35
    if total_km <= 18: return 38
    if total_km <= 30: return 40
    if total_km <= 38: return 42
    return 44


# 3. Iterative DFS to check network connectivity (no RecursionError)
def verify_entire_network(graph):
    visited = set()
    components = []

    for start_node in graph:
        if start_node not in visited:
            comp = set()
            stack = [start_node]
            visited.add(start_node)

            while stack:
                current = stack.pop()
                comp.add(current)
                for neighbor in graph[current]:
                    if neighbor not in visited:
                        visited.add(neighbor)
                        stack.append(neighbor)

            components.append(comp)

    largest = max(components, key=len)
    print(f"[BACKEND OK] Loaded {len(graph)} stops ({len(largest)} connected in main network).")
    if len(components) > 1:
        print(f"[INFO] {len(graph) - len(largest)} isolated stops are in smaller disconnected loops.")
    return True


verify_entire_network(graph)


# 4. Search-based stop picker (replaces printing all 4,000+ stops)
def pick_stop(prompt):
    while True:
        query = input(prompt).strip()
        if query in graph:
            return query

        matches = [s for s in graph if query.lower() in s.lower()]
        if not matches:
            print("  No matching stop found. Try another keyword.")
        elif len(matches) == 1:
            print(f"  Selected: {matches[0]}")
            return matches[0]
        else:
            print(f"  Found {len(matches)} matches (showing top 10):")
            for i, m in enumerate(matches[:10], start=1):
                print(f"    {i}. {m}")
            choice = input("  Enter number to pick (or press Enter to search again): ").strip()
            if choice.isdigit() and 1 <= int(choice) <= min(10, len(matches)):
                return matches[int(choice) - 1]


# 5. Find direct BMTC buses or minimal transfer legs for a path
def get_trip_buses(graph, path):
    if len(path) < 2:
        return "None"

    # Check if any single bus covers the entire path
    direct = set(graph[path[0]][path[1]]["buses"])
    for i in range(1, len(path) - 1):
        direct &= set(graph[path[i]][path[i + 1]]["buses"])

    if direct:
        buses = sorted(direct)
        shown = ", ".join(buses[:6])
        return f"Direct: {shown}" + (f" (+{len(buses) - 6} more)" if len(buses) > 6 else "")

    # Otherwise, group into longest continuous bus legs (transfers)
    legs = []
    i = 0
    while i < len(path) - 1:
        common = set(graph[path[i]][path[i + 1]]["buses"])
        j = i + 1
        while j < len(path) - 1:
            next_common = common & set(graph[path[j]][path[j + 1]]["buses"])
            if not next_common:
                break
            common = next_common
            j += 1
        sample = ", ".join(sorted(common)[:3]) if common else "Walk/Unknown"
        legs.append(f"[{path[i]} -> {path[j]}: {sample}]")
        i = j

    return "Transfer: " + " then ".join(legs)


# 6. Core Dijkstra's algorithm (with optional blocked_edges for alternatives)
def dijkstra(graph, start, destination, blocked_edges=None):
    if start not in graph or destination not in graph:
        return float("inf"), []
    if blocked_edges is None:
        blocked_edges = set()

    pq = [(0.0, start, [start])]
    best_weights = {node: float("inf") for node in graph}
    best_weights[start] = 0.0

    while pq:
        current_weight, current_node, path = heapq.heappop(pq)

        if current_node == destination:
            return round(current_weight, 2), path

        if current_weight > best_weights[current_node]:
            continue

        for neighbor, edge_data in graph[current_node].items():
            if (current_node, neighbor) in blocked_edges or (neighbor, current_node) in blocked_edges:
                continue
            new_weight = current_weight + edge_data["distance"]
            if new_weight < best_weights[neighbor]:
                best_weights[neighbor] = new_weight
                heapq.heappush(pq, (new_weight, neighbor, path + [neighbor]))

    return float("inf"), []


# 7. Optimal route with up to 2 mid-stops
def find_optimal_route(graph, start, destination, mid_stops=None, blocked_edges=None):
    if mid_stops is None:
        mid_stops = []

    best_total_dist = float("inf")
    best_full_path = []

    for order in permutations(mid_stops):
        waypoints = [start] + list(order) + [destination]
        total_dist = 0.0
        full_path = [start]
        possible = True

        for i in range(len(waypoints) - 1):
            leg_dist, leg_path = dijkstra(graph, waypoints[i], waypoints[i + 1], blocked_edges)
            if not leg_path:
                possible = False
                break
            total_dist += leg_dist
            full_path.extend(leg_path[1:])

        if possible and total_dist < best_total_dist:
            best_total_dist = round(total_dist, 2)
            best_full_path = full_path

    return best_total_dist, best_full_path


# 8. Fast alternative routes (blocks 1 edge of the optimal path at a time)
def find_alternative_routes(graph, start, destination, optimal_path, mid_stops=None, limit=5):
    alternatives = []
    seen_paths = {tuple(optimal_path)}

    for i in range(len(optimal_path) - 1):
        blocked = {(optimal_path[i], optimal_path[i + 1])}
        alt_dist, alt_path = find_optimal_route(graph, start, destination, mid_stops, blocked_edges=blocked)
        if alt_path and tuple(alt_path) not in seen_paths:
            seen_paths.add(tuple(alt_path))
            alternatives.append({
                "path": alt_path,
                "distance": alt_dist,
                "cost": bmtc_fare(alt_dist),
                "buses": get_trip_buses(graph, alt_path),
            })

    alternatives.sort(key=lambda r: r["distance"])
    return alternatives[:limit]


# --- User Input Section ---
start = pick_stop("\nSearch START stop: ")
destination = pick_stop("Search DESTINATION stop: ")

if start == destination:
    print("You are already at your destination!")
else:
    # Ask up to 2 mid-stops
    mid_stops = []
    add_mid = input("Add mid-stops? (y/n): ").strip().lower()
    while add_mid == "y" and len(mid_stops) < 2:
        ms = pick_stop(f"Search MID-STOP {len(mid_stops) + 1}: ")
        if ms not in (start, destination) and ms not in mid_stops:
            mid_stops.append(ms)
        if len(mid_stops) < 2:
            add_mid = input("Add another mid-stop? (y/n): ").strip().lower()

    # Ask user preference
    choice = input("Optimize for (1) Shortest Distance or (2) Cheapest Cost? Enter 1 or 2: ").strip()

    best_dist, optimal_path = find_optimal_route(graph, start, destination, mid_stops)

    if not optimal_path:
        print("\nNo bus route connects these two stops.")
    else:
        best_cost = bmtc_fare(best_dist)
        bus_info = get_trip_buses(graph, optimal_path)

        if choice == "2":
            print(f"\nCheapest Route (₹{best_cost} | {best_dist} km): {' -> '.join(optimal_path)}")
        else:
            print(f"\nShortest Route ({best_dist} km | ₹{best_cost}): {' -> '.join(optimal_path)}")
        print(f"BMTC Buses: {bus_info}")

        # Find and display top 5 alternative routes
        top_alternatives = find_alternative_routes(graph, start, destination, optimal_path, mid_stops, limit=5)

        print(f"\nTop {len(top_alternatives)} Alternative Route(s):")
        if not top_alternatives:
            print("  No alternative routes found.")
        else:
            for i, r in enumerate(top_alternatives, start=1):
                print(f"  {i}. {' -> '.join(r['path'])}  |  {r['distance']} km  |  ₹{r['cost']}")
                print(f"  \nBuses: {r['buses']}")