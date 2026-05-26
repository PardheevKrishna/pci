"""Explainable PCI risk model, clean-stream propagation and tokenization sim.

Model
-----
True source vs carrier
    A *true source* handles clear PAN (BAM DS4) and has no upstream provider
    that itself handles clear PAN -- this is where card data genuinely enters
    the enterprise.  Every other PAN-handling or PAN-receiving system is a
    *carrier*: it holds clear PAN only because it receives it.  DS6 Splunk-leak
    systems are treated as sources (PAN confirmed present).

Clean-stream propagation
    Clear PAN spreads along the DAG.  A system is "exposed" (in PCI/CDE scope)
    if it is a source OR an upstream provider *emits* clear PAN to it.
    Tokenizing a system makes it emit CRN instead of clear PAN downstream
    (`emits = False`).  Sources stay in scope; carriers fall out of scope once
    every inbound clear flow is gone.

Risk score (additive, explainable)
    risk = node_risk + flow_risk
      node_risk = per-system weight summed over every exposed system
      flow_risk = per-edge weight summed over every edge still carrying clear
                  PAN (its provider emits clear)

Target state
    Tokenizing every true source removes all clear PAN from the carriers; only
    the (irreducible) sources remain in scope.  That is the target risk.
"""
from __future__ import annotations

# ---- per-system node weight factors (additive) ---------------------------
W_BASE = 10            # any system holding clear card data
W_PAN_STORE = 8        # stores clear PAN at rest
W_FULLTRACK = 12       # full track data - always CDE
W_PIN = 6              # PIN / security code
W_DETOKENIZE = 5       # can detokenize CRN back to PAN
W_PAN_IN_LOGS = 7      # writes PAN to clear-text log files
W_LEAK = 12            # confirmed PAN in Splunk logs (DS6)
W_BLINDSPOT = 6        # in scope but absent from the BAM inventory
W_RESTRICTED = 2       # data classified RESTRICTED

# ---- per-edge clear-PAN flow weight, by connection strength --------------
FLOW_WEIGHT = {"Always": 4, "Cluster": 3, "Occasional": 2, "Infrequent": 1}
FLOW_DEFAULT = 1

MAX_RECOMMENDATIONS = 20
CANDIDATE_POOL = 110


class RiskModel:
    def __init__(self, pcigraph, dataset, metrics):
        self.pg = pcigraph
        self.ds = dataset
        self.metrics = metrics
        self.dag = pcigraph.dag

        self.topo = pcigraph.topo_order()
        self.preds = {n: list(self.dag.predecessors(n)) for n in self.dag}
        self.leak_ids = {r["app_id"] for r in dataset.splunk if r["app_id"]}

        self.pan_handler: dict[str, bool] = {}
        self.is_source: dict[str, bool] = {}
        self.weight: dict[str, float] = {}
        self.breakdown: dict[str, list] = {}
        self.out_flow: dict[str, float] = {}
        self.out_clear: dict[str, int] = {}
        self._init_nodes()

        self.base_exposed, self.base_emits = self.propagate(frozenset())
        self.current_risk = self._risk(self.base_exposed, self.base_emits)

        # all true sources -> the target ("source tokenization programme")
        self.all_sources = sorted(n for n, s in self.is_source.items() if s)
        self.target_exposed, self.target_emits = self.propagate(
            frozenset(self.all_sources))
        self.target_risk = self._risk(self.target_exposed, self.target_emits)

        self.recommended: list[str] = []
        self.rec_steps: list[dict] = []
        self.source_order: list[str] = []
        self.reduction_curve: list[dict] = []
        self._build_recommendations()

    # -- node setup ---------------------------------------------------------
    def _init_nodes(self):
        for n in self.dag.nodes():
            app = self.ds.apps.get(n)
            self.pan_handler[n] = bool(app and app.handles_clear_pan)

        pan_above: dict[str, bool] = {}
        for n in self.topo:
            above = False
            for p in self.preds[n]:
                if self.pan_handler[p] or pan_above[p]:
                    above = True
                    break
            pan_above[n] = above

        for n in self.dag.nodes():
            is_leak = n in self.leak_ids
            self.is_source[n] = (self.pan_handler[n] and not pan_above[n]) or is_leak

            app = self.ds.apps.get(n)
            factors = [("In PCI/CDE scope (holds clear card data)", W_BASE)]
            if app is not None:
                if app.pan_store:
                    factors.append(("Stores clear PAN at rest", W_PAN_STORE))
                if app.fulltrack_process or app.fulltrack_store:
                    factors.append(("Handles full track data", W_FULLTRACK))
                if app.pin_process or app.pin_store:
                    factors.append(("Handles PIN / security code", W_PIN))
                if app.detokenizes:
                    factors.append(("Can detokenize CRN to PAN", W_DETOKENIZE))
                if app.pan_in_logs:
                    factors.append(("Writes PAN to clear-text logs", W_PAN_IN_LOGS))
                if app.data_classification == "RESTRICTED":
                    factors.append(("Data classified RESTRICTED", W_RESTRICTED))
            else:
                factors.append(("Not in BAM inventory (blind spot)", W_BLINDSPOT))
            if is_leak:
                factors.append(("Confirmed PAN in Splunk logs", W_LEAK))
            self.breakdown[n] = [{"factor": f, "points": p} for f, p in factors]
            self.weight[n] = float(sum(p for _, p in factors))

        for n in self.dag.nodes():
            self.out_flow[n] = 0.0
            self.out_clear[n] = 0
        for e in self.ds.edges:
            if e.provider == e.consumer or e.provider not in self.out_flow:
                continue
            self.out_flow[e.provider] += FLOW_WEIGHT.get(
                e.dominant_strength, FLOW_DEFAULT)
            self.out_clear[e.provider] += 1

    # -- propagation --------------------------------------------------------
    def propagate(self, tokenized: frozenset):
        exposed: dict[str, bool] = {}
        emits: dict[str, bool] = {}
        for n in self.topo:
            ex = self.is_source[n]
            if not ex:
                for p in self.preds[n]:
                    if emits.get(p):
                        ex = True
                        break
            exposed[n] = ex
            emits[n] = ex and (n not in tokenized)
        return exposed, emits

    def _risk(self, exposed: dict, emits: dict) -> float:
        node_r = sum(self.weight[n] for n, ex in exposed.items() if ex)
        flow_r = sum(self.out_flow[n] for n, em in emits.items() if em)
        return round(node_r + flow_r, 1)

    def scope_summary(self, exposed: dict, emits: dict) -> dict:
        in_scope = [n for n, ex in exposed.items() if ex]
        sources = [n for n in in_scope if self.is_source[n]]
        node_r = sum(self.weight[n] for n in in_scope)
        flow_r = sum(self.out_flow[n] for n, em in emits.items() if em)
        clear_edges = sum(self.out_clear[n] for n, em in emits.items() if em)
        return {
            "risk_score": round(node_r + flow_r, 1),
            "node_risk": round(node_r, 1),
            "flow_risk": round(flow_r, 1),
            "in_scope_systems": len(in_scope),
            "source_systems": len(sources),
            "reducible_systems": len(in_scope) - len(sources),
            "clear_pan_edges": clear_edges,
            "clean_systems": len(exposed) - len(in_scope),
        }

    # -- tokenization what-if ----------------------------------------------
    def simulate(self, tokenized: list[str]) -> dict:
        tok = frozenset(t for t in tokenized if t in self.dag)
        exposed, emits = self.propagate(tok)
        before = self.scope_summary(self.base_exposed, self.base_emits)
        after = self.scope_summary(exposed, emits)
        descoped = sorted(n for n in self.base_exposed
                          if self.base_exposed[n] and not exposed[n])
        rr = before["risk_score"] - after["risk_score"]
        return {
            "tokenized": sorted(tok),
            "before": before,
            "after": after,
            "risk_reduction": round(rr, 1),
            "risk_reduction_pct": (round(100 * rr / before["risk_score"], 1)
                                   if before["risk_score"] else 0.0),
            "systems_descoped": len(descoped),
            "edges_cleaned": before["clear_pan_edges"] - after["clear_pan_edges"],
            "descoped_systems": descoped[:500],
        }

    # -- greedy recommendation roadmap over true sources --------------------
    def _build_recommendations(self):
        sources = [n for n in self.all_sources
                   if self.base_emits.get(n) and self.out_clear[n] > 0]
        sources.sort(key=lambda n: self.metrics.downstream_reach.get(n, 0),
                     reverse=True)
        pool = sources[:CANDIDATE_POOL]

        chosen: list[str] = []
        chosen_set: set[str] = set()
        for _ in range(min(MAX_RECOMMENDATIONS, len(sources))):
            base_exposed, base_emits = self.propagate(frozenset(chosen_set))
            base_risk = self._risk(base_exposed, base_emits)
            base_edges = sum(self.out_clear[n]
                             for n, em in base_emits.items() if em)
            best, best_gain, best_descoped, best_edges = None, 0.0, 0, 0
            for cand in pool:
                if cand in chosen_set:
                    continue
                exposed, emits = self.propagate(frozenset(chosen_set | {cand}))
                gain = base_risk - self._risk(exposed, emits)
                if gain > best_gain:
                    best, best_gain = cand, gain
                    best_descoped = sum(1 for n in base_exposed
                                        if base_exposed[n] and not exposed[n])
                    best_edges = base_edges - sum(
                        self.out_clear[n] for n, em in emits.items() if em)
            if best is None or best_gain < 1.0:
                break
            chosen.append(best)
            chosen_set.add(best)
            new_risk = base_risk - best_gain
            self.rec_steps.append({
                "rank": len(chosen),
                "app_id": best,
                "app_name": self.ds.nodes.get(best, {}).get("name", best),
                "downstream_reach": self.metrics.downstream_reach.get(best, 0),
                "risk_reduction": round(best_gain, 1),
                "edges_cleaned": best_edges,
                "systems_descoped": best_descoped,
                "cumulative_risk": round(new_risk, 1),
                "cumulative_reduction_pct": (round(
                    100 * (self.current_risk - new_risk) / self.current_risk, 1)
                    if self.current_risk else 0.0),
            })
        self.recommended = chosen

        # full source ordering: greedy picks first, remaining by solo impact
        rest = [n for n in self.all_sources if n not in chosen_set]
        rest.sort(key=lambda n: self.metrics.downstream_reach.get(n, 0),
                  reverse=True)
        self.source_order = chosen + rest
        self._build_curve()

    def _build_curve(self):
        order = self.source_order
        marks = sorted(set([0] + list(range(1, min(20, len(order)) + 1))
                           + list(range(25, len(order), 15)) + [len(order)]))
        curve = []
        for k in marks:
            exposed, emits = self.propagate(frozenset(order[:k]))
            risk = self._risk(exposed, emits)
            curve.append({
                "sources_tokenized": k,
                "risk_score": risk,
                "reduction_pct": (round(
                    100 * (self.current_risk - risk) / self.current_risk, 1)
                    if self.current_risk else 0.0),
            })
        self.reduction_curve = curve

    # -- per-node detail ----------------------------------------------------
    def node_detail(self, n: str) -> dict:
        return {
            "pan_handler": self.pan_handler.get(n, False),
            "true_source": self.is_source.get(n, False),
            "exposed": self.base_exposed.get(n, False),
            "emits_clear_pan": self.base_emits.get(n, False),
            "is_leak_node": n in self.leak_ids,
            "risk_weight": self.weight.get(n, 0.0),
            "outbound_clear_edges": self.out_clear.get(n, 0),
            "weight_breakdown": self.breakdown.get(n, []),
            "scope_class": self.scope_class(n),
        }

    def scope_class(self, n: str) -> str:
        if not self.base_exposed.get(n):
            return "clean"
        return "source" if self.is_source.get(n) else "downstream"
