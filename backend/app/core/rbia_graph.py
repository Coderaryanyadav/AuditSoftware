"""Pure-Python RBIA Relationship & Impact Graph Engine (adapted from AegisLawyer/AegisPolice).

Builds an in-memory graph over live PRAMAAN records:
  ENT -> ERA -> PLN -> AUD -> OBS -> ACT
  CAU -> RSK -> CTR -> STD
Supports BFS shortest_path() and k-hop blast-radius subgraph extraction.
"""
from __future__ import annotations

from collections import defaultdict, deque
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.modules import (
    ControlStandardMapping,
    MasterCause,
    MasterControl,
    MasterRisk,
    StandardClause,
)
from app.models.rbia import (
    ActionPlan,
    AnnualAuditPlan,
    Audit,
    AuditEntity,
    EntityRiskAssessment,
    Observation,
)


class RbiaRelationshipGraph:
    def __init__(self) -> None:
        self.nodes: dict[str, dict[str, Any]] = {}
        self.edges: dict[str, dict[str, Any]] = {}
        self.adjacency: dict[str, list[tuple[str, str, str]]] = defaultdict(list)

    def add_node(self, node_id: str, node_type: str, label: str, meta: dict[str, Any] | None = None) -> None:
        self.nodes[node_id] = {"id": node_id, "type": node_type, "label": label, **(meta or {})}

    def add_edge(self, src: str, dst: str, rel: str) -> None:
        if src not in self.nodes or dst not in self.nodes:
            return
        eid = f"{src}->{dst}:{rel}"
        if eid in self.edges:
            return
        self.edges[eid] = {"id": eid, "source": src, "target": dst, "rel": rel}
        self.adjacency[src].append((dst, eid, rel))
        self.adjacency[dst].append((src, eid, f"REV_{rel}"))

    def shortest_path(self, source_id: str, target_id: str, max_depth: int = 6) -> list[dict[str, Any]] | None:
        if source_id not in self.nodes or target_id not in self.nodes:
            return None
        if source_id == target_id:
            return [{"node_id": source_id, "label": self.nodes[source_id]["label"], "rel": None}]
        queue: deque[tuple[str, list[dict[str, Any]], int]] = deque(
            [(source_id, [{"node_id": source_id, "label": self.nodes[source_id]["label"], "rel": None}], 0)]
        )
        visited = {source_id}
        while queue:
            cur, path, depth = queue.popleft()
            if depth >= max_depth:
                continue
            for nxt, _eid, rel in self.adjacency.get(cur, []):
                step = {"node_id": nxt, "label": self.nodes[nxt]["label"], "rel": rel}
                if nxt == target_id:
                    return path + [step]
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append((nxt, path + [step], depth + 1))
        return None

    def k_hop_subgraph(self, center_id: str, k: int = 2) -> dict[str, Any]:
        if center_id not in self.nodes:
            return {"center": center_id, "nodes": [], "edges": [], "stats": {"node_count": 0, "edge_count": 0}}
        nodes_set = {center_id}
        edges_set: set[str] = set()
        frontier = {center_id}
        for _ in range(max(1, min(k, 4))):
            nxt_frontier: set[str] = set()
            for nid in frontier:
                for nb, eid, _ in self.adjacency.get(nid, []):
                    nodes_set.add(nb)
                    edges_set.add(eid)
                    nxt_frontier.add(nb)
            frontier = nxt_frontier
        sub_nodes = [self.nodes[n] for n in sorted(nodes_set)]
        sub_edges = [self.edges[e] for e in sorted(edges_set)]
        return {
            "center": center_id,
            "nodes": sub_nodes[:120],
            "edges": sub_edges[:200],
            "stats": {"node_count": len(sub_nodes), "edge_count": len(sub_edges)},
        }

    def stats(self) -> dict[str, int]:
        by_type: dict[str, int] = {}
        for n in self.nodes.values():
            by_type[n["type"]] = by_type.get(n["type"], 0) + 1
        return {"total_nodes": len(self.nodes), "total_edges": len(self.edges), **by_type}


async def build_live_rbia_graph(session: AsyncSession) -> RbiaRelationshipGraph:
    g = RbiaRelationshipGraph()

    ents = {e.id: e.display_id for e in (await session.execute(select(AuditEntity.id, AuditEntity.display_id, AuditEntity.entity_name))).all()}
    for e in (await session.execute(select(AuditEntity))).scalars().all():
        g.add_node(e.display_id, "ENTITY", e.entity_name, {"entity_type": e.entity_type})

    eras = {}
    for er in (await session.execute(select(EntityRiskAssessment))).scalars().all():
        eras[er.id] = er.display_id
        g.add_node(er.display_id, "ERA", f"Cell {er.matrix_cell} ({er.composite_rating})")
        if er.entity_id in ents:
            g.add_edge(ents[er.entity_id], er.display_id, "ASSESSED_BY")

    plans = {}
    for p in (await session.execute(select(AnnualAuditPlan))).scalars().all():
        plans[p.id] = p.display_id
        g.add_node(p.display_id, "PLAN", f"{p.financial_year} {p.planned_quarter} ({p.status})")
        if p.era_id in eras:
            g.add_edge(eras[p.era_id], p.display_id, "PLANNED_AS")

    audits = {}
    for a in (await session.execute(select(Audit))).scalars().all():
        audits[a.id] = a.display_id
        g.add_node(a.display_id, "AUDIT", a.audit_title, {"status": a.status})
        if a.entity_id in ents:
            g.add_edge(ents[a.entity_id], a.display_id, "AUDITED_BY")
        if a.plan_id and a.plan_id in plans:
            g.add_edge(plans[a.plan_id], a.display_id, "LAUNCHED_AS")

    obs_map = {}
    for o in (await session.execute(select(Observation))).scalars().all():
        obs_map[o.id] = o.display_id
        g.add_node(o.display_id, "OBSERVATION", o.title, {"severity": o.severity, "status": o.status})
        if o.audit_id in audits:
            g.add_edge(audits[o.audit_id], o.display_id, "RAISED")

    for act in (await session.execute(select(ActionPlan))).scalars().all():
        g.add_node(act.display_id, "ACTION_PLAN", act.action_description[:80], {"status": act.status})
        if act.observation_id in obs_map:
            g.add_edge(obs_map[act.observation_id], act.display_id, "REMEDIATED_BY")

    causes = {}
    for c in (await session.execute(select(MasterCause.id, MasterCause.display_id, MasterCause.title))).all():
        causes[c.id] = c.display_id
        g.add_node(c.display_id, "CAUSE", c.title[:80])

    risks = {}
    for r in (await session.execute(select(MasterRisk.id, MasterRisk.display_id, MasterRisk.cause_id, MasterRisk.risk_event))).all():
        risks[r.id] = r.display_id
        g.add_node(r.display_id, "RISK", r.risk_event[:80])
        if r.cause_id in causes:
            g.add_edge(causes[r.cause_id], r.display_id, "LEADS_TO")

    ctrs = {}
    for ct in (await session.execute(select(MasterControl.id, MasterControl.display_id, MasterControl.cause_id, MasterControl.risk_id, MasterControl.control_title))).all():
        ctrs[ct.id] = ct.display_id
        g.add_node(ct.display_id, "CONTROL", ct.control_title[:80])
        if ct.cause_id in causes:
            g.add_edge(ct.display_id, causes[ct.cause_id], "MITIGATES_CAUSE")
        if ct.risk_id in risks:
            g.add_edge(ct.display_id, risks[ct.risk_id], "MITIGATES_RISK")

    stds = {}
    for st in (await session.execute(select(StandardClause.id, StandardClause.display_id, StandardClause.clause_title))).all():
        stds[st.id] = st.display_id
        g.add_node(st.display_id, "STANDARD", st.clause_title[:80])

    for mp in (await session.execute(select(ControlStandardMapping))).scalars().all():
        if mp.control_id in ctrs and mp.standard_clause_id in stds:
            g.add_edge(ctrs[mp.control_id], stds[mp.standard_clause_id], "MAPS_TO_CLAUSE")

    return g
