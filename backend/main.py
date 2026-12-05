from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from graph import load_graph
from algorithms import find_route

app = FastAPI(title="Naksha Bus Route Finder")

# Without this, the browser blocks the frontend from calling the backend
app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])

G = load_graph()
STOPS = [
    {"id": n, "name": n, "lat": G["coords"][n][0], "lon": G["coords"][n][1]}
    for n in G["nodes"] if n in G["coords"] and n in G["adj"]
]


@app.get("/stops")
def stops():
    """All stops that have coordinates and at least one bus connection."""
    return STOPS


@app.get("/search")
def search(q: str, limit: int = 20):
    """Type-to-search for the frontend: /search?q=maj"""
    q = q.strip().lower()
    if not q:
        return []
    starts = [s for s in STOPS if s["name"].lower().startswith(q)]
    contains = [s for s in STOPS if q in s["name"].lower() and s not in starts]
    return (starts + contains)[:limit]


@app.get("/route")
def route(source: str, dest: str, mode: str = "transfers"):
    try:
        return find_route(G, source, dest, mode)
    except ValueError as e:
        return JSONResponse(status_code=404, content={"error": str(e)})
