"""Accessibility-aware route search.

The shortest walk is not assumed to be the best walk. Mandatory constraints remove
edges. Preferences change the cost. Unknown and unverified edges are never returned
as a confirmed accessible route.
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass

from app.constants import BLOCKED_STATUSES


@dataclass
class NodeView:
    id: int
    code: str
    name: str
    short_name: str
    kind: str
    floor_name: str
    floor_level: int
    operational_status: str
    verification_status: str


@dataclass
class EdgeView:
    id: int
    source_id: int
    dest_id: int
    distance_m: int
    has_stairs: bool
    step_free: bool
    has_ramp: bool
    elevator_dependent: bool
    depends_on_location_id: int | None
    surface_condition: str
    status: str
    verification_status: str


@dataclass
class ProfileView:
    step_free_only: bool = False
    avoid_stairs: bool = False
    avoid_stairs_mandatory: bool = False
    prefer_ramps: bool = False
    prefer_elevators: bool = False
    minimize_walking: bool = False
    avoid_long_standing: bool = False
    prefer_accessible_waiting: bool = False
    staff_assistance: bool = False


def _blocked(status: str) -> bool:
    return status in BLOCKED_STATUSES


def edge_cost(edge: EdgeView, nodes: dict[int, NodeView], profile: ProfileView, *, require_verified: bool, allow_unknown: bool):
    src = nodes[edge.source_id]
    dst = nodes[edge.dest_id]
    dep = nodes.get(edge.depends_on_location_id) if edge.depends_on_location_id else None

    if _blocked(src.operational_status) or _blocked(dst.operational_status):
        return None
    if dep and _blocked(dep.operational_status):
        return None
    if _blocked(edge.status):
        return None
    if edge.status == "restricted" or src.operational_status == "restricted" or dst.operational_status == "restricted":
        return None
    if dep and dep.operational_status == "restricted":
        return None

    unknown_edge = edge.status == "unknown" or (dep is not None and dep.operational_status == "unknown")
    if unknown_edge and not allow_unknown:
        return None
    if require_verified and edge.verification_status != "verified":
        return None

    if profile.step_free_only and (edge.has_stairs or not edge.step_free):
        return None
    if profile.avoid_stairs_mandatory and edge.has_stairs:
        return None

    weight = float(max(edge.distance_m, 1))
    stairs_preference = profile.avoid_stairs and not profile.avoid_stairs_mandatory and not profile.step_free_only
    if profile.minimize_walking:
        if edge.has_stairs and stairs_preference:
            weight *= 1.15
    else:
        if edge.has_stairs and stairs_preference:
            weight += 80
        if edge.has_ramp and profile.prefer_ramps:
            weight = max(1.0, weight - 5)
        if edge.elevator_dependent and profile.prefer_elevators:
            weight = max(1.0, weight - 5)
    return weight


def _graph(edges: list[EdgeView]):
    graph: dict[int, list[EdgeView]] = {}
    for edge in edges:
        graph.setdefault(edge.source_id, []).append(edge)
    return graph


def shortest_path(nodes, edges, start: int, goal: int, profile: ProfileView, *, require_verified: bool, allow_unknown: bool):
    if start == goal:
        return [], 0.0
    if start not in nodes or goal not in nodes:
        return None
    graph = _graph(edges)
    dist = {start: 0.0}
    prev_edge: dict[int, EdgeView] = {}
    seen: set[int] = set()
    heap = [(0.0, start)]
    while heap:
        cost, current = heapq.heappop(heap)
        if current in seen:
            continue
        seen.add(current)
        if current == goal:
            break
        for edge in graph.get(current, []):
            weight = edge_cost(edge, nodes, profile, require_verified=require_verified, allow_unknown=allow_unknown)
            if weight is None:
                continue
            nxt = edge.dest_id
            scored = cost + weight
            if scored < dist.get(nxt, float("inf")):
                dist[nxt] = scored
                prev_edge[nxt] = edge
                heapq.heappush(heap, (scored, nxt))
    if goal not in dist:
        return None
    chosen = []
    cursor = goal
    while cursor != start:
        edge = prev_edge.get(cursor)
        if edge is None:
            return None
        chosen.append(edge)
        cursor = edge.source_id
    chosen.reverse()
    return chosen, dist[goal]


def _chain(nodes, edges, starts: list[int], waypoints: list[int], profile, *, require_verified: bool, allow_unknown: bool):
    if not waypoints:
        return []
    chosen: list[EdgeView] = []
    options = list(starts)
    for target in waypoints:
        best = None
        best_cost = None
        for start in options:
            found = shortest_path(
                nodes,
                edges,
                start,
                target,
                profile,
                require_verified=require_verified,
                allow_unknown=allow_unknown,
            )
            if found is None:
                continue
            path, cost = found
            if best is None or cost < best_cost:
                best = path
                best_cost = cost
        if best is None:
            return None
        chosen.extend(best)
        options = [target]
    return chosen


def _flags(edges: list[EdgeView]):
    return {
        "total_distance_m": sum(edge.distance_m for edge in edges),
        "uses_stairs": any(edge.has_stairs or not edge.step_free for edge in edges),
        "uses_elevator": any(edge.elevator_dependent for edge in edges),
        "uses_ramp": any(edge.has_ramp for edge in edges),
    }


def _location_ids(edges: list[EdgeView]):
    if not edges:
        return []
    ids = [edges[0].source_id]
    for edge in edges:
        ids.append(edge.dest_id)
    return ids


def _warnings(edges: list[EdgeView], nodes: dict[int, NodeView]):
    warnings = []
    fully = True
    seen_locations = []
    for edge in edges:
        src = nodes[edge.source_id]
        dst = nodes[edge.dest_id]
        if edge.verification_status != "verified":
            fully = False
            warnings.append(f"The link from {src.name} to {dst.name} is not verified.")
        if edge.status == "unknown":
            fully = False
            warnings.append(f"The link from {src.name} to {dst.name} has an unknown condition and is not marked accessible.")
        if edge.surface_condition == "unknown":
            fully = False
            warnings.append(f"The surface between {src.name} and {dst.name} is unknown.")
        for node in (src, dst):
            if node.id in seen_locations:
                continue
            seen_locations.append(node.id)
            if node.operational_status == "unknown":
                fully = False
                warnings.append(f"{node.name} has unknown status. Unknown is not treated as accessible.")
            elif node.verification_status != "verified":
                fully = False
                warnings.append(f"{node.name} has not been verified in the sample records.")
    return fully, warnings


def _unavailable_names(nodes: dict[int, NodeView]):
    return [node.name for node in nodes.values() if _blocked(node.operational_status)]


def _describe_unverified(edges: list[EdgeView], nodes: dict[int, NodeView]):
    bits = []
    for edge in edges:
        if edge.verification_status != "verified" or edge.status == "unknown" or edge.surface_condition == "unknown":
            src = nodes[edge.source_id].name
            dst = nodes[edge.dest_id].name
            bits.append(f"{src} to {dst} ({edge.verification_status}, status {edge.status.replace('_', ' ')})")
    return bits


def plan_route(nodes: dict[int, NodeView], edges: list[EdgeView], entrance_ids: list[int], waypoints: list[int], profile: ProfileView, fixed_start: int | None = None):
    starts = [fixed_start] if fixed_start else list(entrance_ids)
    starts = [item for item in starts if item in nodes and not _blocked(nodes[item].operational_status)]
    base = {
        "ok": False,
        "can_start": False,
        "validation_status": "no_route",
        "explanation": "",
        "warnings": [],
        "notes": [],
        "total_distance_m": 0,
        "uses_stairs": False,
        "uses_elevator": False,
        "uses_ramp": False,
        "edges": [],
        "location_ids": [],
        "contact_staff": True,
    }
    if not starts:
        base["explanation"] = "No usable entrance is available in the building records."
        return base
    if not waypoints:
        base["explanation"] = "This service has no destinations in the building records."
        return base

    verified = _chain(nodes, edges, starts, waypoints, profile, require_verified=True, allow_unknown=False)
    if verified is not None:
        fully, warnings = _warnings(verified, nodes)
        flags = _flags(verified)
        status = "verified_accessible" if fully else "verified_with_unknowns"
        if status == "verified_accessible":
            explanation = "This route uses verified sample-data connections and meets your mandatory access requirements."
        else:
            explanation = "A route meets your mandatory requirements, but some facilities on it are unknown or unverified. Those places are not marked accessible."
        notes = []
        if profile.avoid_long_standing:
            notes.append("You asked to avoid long standing. If this service has a queue, ask staff about seating. Waiting conditions are shown only when a facility record exists.")
        if profile.staff_assistance:
            notes.append("You opted to ask for staff help. You can request assistance on the live journey.")
        if profile.step_free_only:
            notes.append("Step-free routes only is mandatory, so stairs were excluded.")
        elif profile.avoid_stairs_mandatory:
            notes.append("Avoiding stairs is mandatory for this journey, so stair connections were excluded.")
        elif profile.minimize_walking:
            notes.append("Walking distance was prioritised among routes that meet your requirements.")
        return {
            "ok": True,
            "can_start": True,
            "validation_status": status,
            "explanation": explanation,
            "warnings": warnings,
            "notes": notes,
            "edges": verified,
            "location_ids": _location_ids(verified),
            "contact_staff": False,
            **flags,
        }

    relaxed = _chain(nodes, edges, starts, waypoints, profile, require_verified=False, allow_unknown=True)
    unavailable = _unavailable_names(nodes)
    if relaxed:
        questionable = _describe_unverified(relaxed, nodes)
        detail = ""
        if questionable:
            detail = " Not used, because it is not confirmed accessible: " + "; ".join(questionable) + "."
        blocked = ""
        if unavailable:
            blocked = " Currently unavailable: " + ", ".join(unavailable) + "."
        base["validation_status"] = "no_verified_route"
        base["explanation"] = (
            "No verified route meets your access requirements with the current facility status."
            + blocked
            + " Another connection exists in the sample data, but it is not verified or its condition is unknown."
            + detail
            + " Contact staff if you need help. An unverified route is not offered as an accessible journey."
        )
        return base

    constraint = ""
    if profile.step_free_only or profile.avoid_stairs_mandatory:
        constraint = " Stair connections were excluded by your mandatory access requirements."
    blocked = ""
    if unavailable:
        blocked = " Currently unavailable: " + ", ".join(unavailable) + "."
    base["explanation"] = (
        "No route satisfies your mandatory access requirements with the current facility status."
        + blocked
        + constraint
        + " Contact staff and do not treat an unknown facility as accessible."
    )
    return base


def describe_edge(edge: EdgeView, src: NodeView, dst: NodeView) -> str:
    distance = f"About {edge.distance_m} metres, from the sample building data."
    if edge.elevator_dependent:
        return f"Take the elevator from {src.name} to {dst.name}. This part of the route depends on the elevator. {distance}"
    if edge.has_stairs or not edge.step_free:
        return f"Use the stairs from {src.name} to {dst.name}. This segment includes stairs and is not step-free. {distance}"
    if edge.has_ramp:
        return f"Follow the ramp from {src.name} toward {dst.name}. This segment is step-free. {distance}"
    if dst.kind == "counter":
        floor = dst.floor_name or "this floor"
        return f"Continue along the {floor.lower()} walkway. {dst.name} is ahead. This segment is step-free. {distance}"
    if src.floor_level != dst.floor_level:
        return f"Continue from {src.name} to {dst.name} on {dst.floor_name}. This segment is step-free. {distance}"
    return f"Continue from {src.name} to {dst.name}. This segment is step-free. {distance}"
