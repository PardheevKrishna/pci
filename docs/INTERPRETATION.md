# How to Interpret PCI DataFlow

A short guide to reading the solution — the graph, the risk model and the
tokenization recommendations.

## 1. The data-flow graph

Every node is an **application**; every edge is a **dependency**.

- Edge direction follows the BAM data dictionary: *From Application → To
  Application* means "consumes from / depends on". So **PCI data flows from the
  provider to the consumer** — edges in PCI DataFlow always point the way card
  data travels.
- A system's **downstream** = everything that (transitively) receives its data.
  A primary *distributor* has high downstream reach.

### Node colour — PCI scope

| Colour | Class | Meaning |
|--------|-------|---------|
| 🔴 Red | **True source** | Handles clear PAN and has *no* upstream PAN provider — card data originates here. Irreducible. |
| 🟠 Orange | **In scope (reducible)** | Holds clear PAN *only because it flows in*. Can leave PCI scope once its inbound clear-PAN flows are tokenized. |
| 🟢 Green | **Out of scope** | No clear PAN reaches it. |
| Gold ring | **Splunk leak** | Confirmed PAN found in this system's logs (DS6). |

### Edge style — provenance

The solution **always distinguishes authoritative metadata from inferred
evidence** (a scored requirement):

- **Solid** — BAM metadata edge (DS1–DS3). Authoritative.
- **Dashed** — Inferred edge (DS5 survey / DS6 Splunk). Lower confidence.
- **Dotted gold** — A cycle-resolved *back-edge* (see §2).
- **Red tint** — The edge currently carries clear PAN.

## 2. Cycle → DAG transformation

BAM dependency data is **not acyclic** — it contains reciprocal and circular
dependencies. PCI DataFlow transforms it into a DAG with one explainable rule:

> For every cycle, the **weakest edge** is designated a *back-edge*:
> inferred before metadata → then weaker connection strength
> (Infrequent < Occasional < Cluster < Always) → then staler `sys_updated_on`.

No system is removed and no edge is deleted — back-edges are flagged and stay
visible. The Overview shows how many cycles were found and resolved.

## 3. The risk model

Enterprise risk is **additive and fully traceable** — every point maps to a
named factor (shown in the node detail panel and the risk view).

```
risk = node_risk + flow_risk
```

- **node_risk** — for every in-scope system, a weight built from its BAM
  attestation: base 10, +8 stores clear PAN, +12 full track data, +6 PIN,
  +5 detokenizes, +7 PAN in clear-text logs, +12 confirmed Splunk leak,
  +6 not in BAM (blind spot).
- **flow_risk** — for every edge still carrying clear PAN, a weight by
  connection strength (Always 4 / Cluster 3 / Occasional 2 / Infrequent 1).

### Clean-stream propagation

Clear PAN spreads along the DAG. A system is **exposed** (in scope) if it is a
true source *or* an upstream provider **emits** clear PAN to it. **Tokenizing**
a system makes it emit CRN instead of clear PAN — its consumers stop receiving
clear card numbers. A reducible system leaves scope once *every* inbound clear
flow is gone. True sources stay in scope (they originate PAN) but, once
tokenized, protect everything downstream.

## 4. Reading the recommendations

- The **reduction curve** (Overview / Simulator) plots enterprise risk as true
  sources are tokenized in priority order. It is intentionally honest: the
  curve is convex — piecemeal tokenization has limited effect, and the full
  value (~94.5%) is realized by completing the source-tokenization programme.
  That convexity is itself a decision-support finding.
- The **recommended roadmap** is a greedy, highest-impact-first ordering of the
  true source systems — the sequence in which to tokenize.
- The **target risk** is the state after every true source emits CRN: only the
  irreducible sources remain in scope.

## 5. The five tabs

- **Overview** — start here. The KPIs, the opportunity and the reduction curve.
- **Graph Explorer** — "PCI sources & flow" for the big picture, "Most
  connected" for the hubs, "Focused" to centre on one system. The side panel
  ranks the most influential systems; click any node for its risk breakdown,
  lineage (providers/consumers) and dependencies.
- **Tokenization Simulator** — apply the recommended roadmap or pick your own
  set; watch systems de-scope in real time.
- **Leakage & Signals** — *Blind spots*: where BAM's self-reported PCI flags
  are wrong (Splunk caught PAN). *Change signals*: what to review for newly
  emerging PCI scope.
- **Executive Report** — the printable summary for non-technical stakeholders.
