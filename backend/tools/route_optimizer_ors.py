# backend/tools/route_optimizer_ors.py
"""
Route optimization using OpenRouteService Matrix API + OR-Tools.

Behavior:
- Builds an ORS matrix (distance/time) for given depot + stops.
- Uses OR-Tools (routing) to solve a basic VRP/TSP for a single vehicle (or multiple vehicles if vehicle_count > 1).
- Requires ORS_API_KEY from config.
- Returns:
    {
      "order": [indices...],
      "stops_ordered": [{lat, lon, original_index}, ...],
      "total_distance_m": ...,
      "total_duration_s": ...
    }

Notes:
- This module is resilient: if ORS fails (no API key / network), it will fallback to Haversine distance matrix.
- For performance and simplicity, route size should be reasonably small (< 50 locations).
"""

import os
import math
import requests
from typing import List, Dict, Any
import numpy as np
from ortools.constraint_solver import pywrapcp, routing_enums_pb2

from .. import config
from ..utils.geo_utils import haversine_meters

ORS_MATRIX_URL = "https://api.openrouteservice.org/v2/matrix/driving-car"

def _call_ors_matrix(locations: List[List[float]]) -> Dict[str, Any]:
    """
    Call ORS matrix endpoint with list of [lon, lat] coordinates.
    Returns dict with 'distances' (meters) and 'durations' (seconds) matrices.
    """
    headers = {"Authorization": config.ORS_API_KEY, "Content-Type": "application/json"}
    body = {
        "locations": locations,
        "metrics": ["distance", "duration"],
        "units": "m"
    }
    try:
        resp = requests.post(ORS_MATRIX_URL, json=body, headers=headers, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        distances = data.get("distances")
        durations = data.get("durations")
        if distances and durations:
            return {"distances": distances, "durations": durations}
    except Exception as e:
        # ORS call failed; caller will fallback
        return {"error": str(e)}
    return {"error": "Unknown ORS error"}

def _haversine_matrix(coords: List[Dict[str, float]]) -> Dict[str, Any]:
    n = len(coords)
    dist = [[0]*n for _ in range(n)]
    dur = [[0]*n for _ in range(n)]
    # assume avg speed 50 km/h => 13.888... m/s
    avg_speed_mps = 50_000/3600.0
    for i in range(n):
        for j in range(n):
            if i == j:
                dist[i][j] = 0
                dur[i][j] = 0
            else:
                d = haversine_meters(coords[i]["lat"], coords[i]["lon"], coords[j]["lat"], coords[j]["lon"])
                dist[i][j] = float(d)
                dur[i][j] = float(d / avg_speed_mps)
    return {"distances": dist, "durations": dur}

def _solve_tsp(distance_matrix: List[List[float]], vehicle_count: int = 1, depot_index: int = 0) -> Dict[str, Any]:
    """
    Solve TSP/VRP using OR-Tools capacity-free routing with distance matrix.
    Returns node order (visiting sequence).
    """
    n = len(distance_matrix)
    manager = pywrapcp.RoutingIndexManager(n, vehicle_count, depot_index)
    routing = pywrapcp.RoutingModel(manager)

    def distance_callback(from_index, to_index):
        from_node = manager.IndexToNode(from_index)
        to_node = manager.IndexToNode(to_index)
        return int(distance_matrix[from_node][to_node])

    transit_callback_index = routing.RegisterTransitCallback(distance_callback)
    routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)

    # Setting first solution heuristic.
    search_parameters = pywrapcp.DefaultRoutingSearchParameters()
    search_parameters.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    # Solve
    solution = routing.SolveWithParameters(search_parameters)
    if solution:
        order = []
        for vehicle_id in range(vehicle_count):
            index = routing.Start(vehicle_id)
            while not routing.IsEnd(index):
                node = manager.IndexToNode(index)
                order.append(node)
                index = solution.Value(routing.NextVar(index))
            # append the end node (depot) if you want, but usually omitted
        # ensure unique order preserving sequence
        seen = set()
        final_order = []
        for o in order:
            if o not in seen:
                final_order.append(o)
                seen.add(o)
        return {"order": final_order}
    return {"error": "No solution found"}

def optimize_route(depot: Dict[str, float], stops: List[Dict[str, float]], vehicle_count: int = 1) -> Dict[str, Any]:
    """
    Public entrypoint.

    Args:
        depot: {"lat": float, "lon": float}
        stops: [{"lat": float, "lon": float}, ...]
        vehicle_count: int

    Returns: dict with ordered stops and total metrics
    """
    # Build locations list [depot, ...stops] as ORS expects [lon, lat]
    coords = [depot] + stops
    ors_locations = [[c["lon"], c["lat"]] for c in coords]

    # Try ORS matrix first if API key present and not placeholder
    matrix = None
    if config.ORS_API_KEY and "YOUR_ORS_API_KEY" not in config.ORS_API_KEY:
        m = _call_ors_matrix(ors_locations)
        if "distances" in m and "durations" in m:
            matrix = m

    if not matrix:
        # fallback to Haversine-based matrix
        matrix = _haversine_matrix(coords)

    distances = matrix["distances"]
    durations = matrix["durations"]

    # Solve TSP on distance matrix
    res = _solve_tsp(distances, vehicle_count=vehicle_count, depot_index=0)
    if "error" in res:
        return {"error": res["error"], "matrix_available": True}

    order = res["order"]
    # compute totals by summing pairwise distances/durations along route
    total_distance = 0.0
    total_duration = 0.0
    for i in range(len(order)-1):
        a = order[i]
        b = order[i+1]
        total_distance += distances[a][b]
        total_duration += durations[a][b]
    # Optionally return to depot
    # total_distance += distances[order[-1]][0]
    # total_duration += durations[order[-1]][0]

    stops_ordered = []
    for idx in order:
        obj = {"index": idx, "lat": coords[idx]["lat"], "lon": coords[idx]["lon"]}
        stops_ordered.append(obj)

    return {
        "order": order,
        "stops_ordered": stops_ordered,
        "total_distance_m": float(total_distance),
        "total_duration_s": float(total_duration),
        "matrix_available": True
    }
