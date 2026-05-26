# AI Roadmap — Optional Extensions

PCI DataFlow ships **without** an AI component, by deliberate choice: the
datasets are *Internal Use Only* and must not leave the Wells Fargo network,
and the core scoring (explainability, accuracy, decision support) is fully met
by the deterministic model. This document lists AI extensions to add later.

## Ground rule: data residency

Every idea below must run on a **sanctioned in-network model** — Wells Fargo
Tachyon / executive Copilot endpoints — never a public API. Treat the AI layer
as advisory: it explains, drafts and suggests; the deterministic risk model
remains the source of truth, and every AI claim must cite the data it used.

## Where AI plugs in

The architecture already has the seams for this:

- Add `backend/app/ai.py` and a thin `/api/ask` + `/api/explain` route in
  `main.py`. `AppState` already exposes every graph/risk/insight query the AI
  would need as a tool surface.
- The frontend has a clean view pattern — an "Assistant" tab drops in beside
  the existing eight with no refactor.

---

## Proposed features (priority order)

### 1. Natural-language graph query  ★ highest value
"Which non-PCI systems receive clear PAN from PCOZ?" → the LLM maps the
question to existing backend functions (`node`, `lineage`, `simulate`,
`heavy_hitters`) via tool-calling, runs them, and answers with citations.
- **Why:** makes the tool usable by non-technical risk & compliance staff.
- **Effort:** medium. Tool-calling over the existing `AppState` methods.

### 2. Auto-generated "why" narratives
For any system, the LLM turns the deterministic risk breakdown + lineage into
a plain-English paragraph: *why* it is in scope, *what* would de-scope it.
- **Why:** directly strengthens the explainability scoring criterion.
- **Effort:** low. Feed `node_detail` + top lineage paths into a prompt.

### 3. Dependency extraction from unstructured text
DS4 `TECHNICAL_DESCRIPTION` is free text; DS5 upstream values are messy
("OK - Doikn JIU", "U/H"). An LLM can (a) extract probable dependencies and
PAN-handling mentioned in descriptions that BAM never recorded, and (b) resolve
survey free-text to canonical app IDs far better than the current heuristic in
`data_loader._resolve()`. New relationships enter as **inferred** edges.
- **Why:** finds undocumented exposure — the heart of the problem statement.
- **Effort:** medium. New edges flow through the existing inferred-edge path.

### 4. Change-signal triage & briefing
The Change Signals view raises 800+ items. An LLM clusters and summarizes them
into a short prioritized briefing, and refines severity from context.
- **Why:** turns a long feed into an actionable morning report.
- **Effort:** low–medium.

### 5. Blind-spot prediction (classical ML, not LLM)
Train a classifier on graph features (node2vec embeddings, centrality, scope
class) using the DS6 confirmed leaks as positive labels, to predict *other*
non-PCI systems likely to be handling PAN.
- **Why:** proactive detection beyond what Splunk has already caught.
- **Effort:** medium. Fully offline; no LLM, no residency concern.

### 6. Constraint-aware roadmap optimization
Today the roadmap is a greedy heuristic. Replace/augment it with an ILP or
RL optimizer that respects business constraints ("App X is frozen this
quarter", "tokenize Merchant Services first"), gathered via the NL interface.
- **Why:** moves from "what's optimal" to "what's optimal *and feasible*".
- **Effort:** higher.

### 7. Audience-tailored report drafting
The LLM drafts the Executive Report narrative for a chosen audience (board,
engineering, audit), citing the same numbers the deterministic report uses.
- **Why:** communication scoring; saves manual write-ups.
- **Effort:** low.

---

## Guardrails

- **Cite or abstain** — every AI answer references the systems/datasets it
  used; if the deterministic model has no data, the AI says so.
- **Advisory only** — AI never overrides the risk score or the recommended
  roadmap; it explains and proposes.
- **Inferred stays inferred** — anything AI-derived is tagged inferred /
  lower-confidence, exactly like DS5/DS6 today, and visually distinct.
- **Reproducible** — log prompts and tool calls so any AI-assisted finding can
  be audited.
