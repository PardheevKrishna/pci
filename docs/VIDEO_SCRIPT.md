# Demo Video Script — PCI DataFlow

Target length **~3.5 minutes**. Narration in quotes; on-screen actions in
brackets.

---

### 0:00 — The problem (20s)
> "Across the enterprise, PCI cardholder data spreads system to system, often
> without a business need. Nobody can see where it originates, where it goes,
> or where to intervene. PCI DataFlow makes that visible — and shows where
> tokenization pays off most."

[Open the app at the Overview tab.]

### 0:20 — Overview: the headline (40s)
> "From six BAM, survey and Splunk extracts we mapped 2,860 systems and 14,595
> dependencies. 1,976 systems are in PCI scope today — but only 160 are *true
> sources* where card data originates. The other 1,816 are in scope simply
> because clear PAN flows to them."

[Point to the KPI cards, then the gold "tokenization opportunity" card.]

> "Tokenize those 160 true sources and 94.5% of enterprise PCI risk disappears.
> This curve is the programme — and it shows piecemeal effort won't cut it."

### 1:00 — Graph Explorer (40s)
[Open Graph Explorer.]
> "Here's the data-flow graph. Red nodes are true sources, orange are in scope
> only by propagation, green are clean. Solid edges are authoritative BAM
> metadata; dashed edges are inferred from survey and Splunk — we never blur
> that line."

[Click a large red node.]
> "Click any system for its risk breakdown — every point traces to a named
> factor. This is fully explainable."

### 1:40 — Where to start (25s)
[Still in Graph Explorer — point to the "Most influential systems" side panel.]
> "The side panel ranks systems by centrality — these distribute clear card
> numbers to the most others. Tokenizing the top of this list clears the most
> flows at once. Click one to centre the graph on it."

### 2:05 — Tokenization Simulator: the key moment (50s)
[Open Tokenization Simulator, click "Apply recommended roadmap".]
> "The simulator is a safe sandbox. Apply the recommended roadmap and the model
> re-propagates clear PAN across the graph — watch systems drop out of scope."

[Click "Tokenize all true sources".]
> "Tokenize every true source and risk falls from 70,000 to under 4,000 —
> 1,800-plus systems exit the Cardholder Data Environment. One targeted
> intervention class, enterprise-wide impact. No production system is touched —
> this is decision support, not remediation."

### 2:55 — Leakage & Signals (25s)
[Open Leakage & Signals.]
> "We also catch what BAM gets wrong: 115 systems had real card numbers in
> their Splunk logs — 111 of them flagged 'not PCI'. And Change Signals flags
> emerging exposure before it becomes a breach."

### 3:20 — Executive Report & close (20s)
[Open Executive Report.]
> "One click produces a board-ready report. PCI DataFlow turns six messy
> extracts into a clear, explainable case for action — and the exact roadmap
> to a 94.5% smaller PCI footprint."

[End on the Overview.]

---

**Recording per company policy:** draft this script in Word, use Word
read-aloud for the soundtrack, record in Audacity, capture the screen with
Snip-It while listening, upload to SharePoint to merge audio and video.
