# PCI DataFlow — A Plain-English Explainer

*Team **FinCards** · Wells Fargo PCI Hackathon 2026*

This explains the problem and our solution in simple terms, for anyone — no
technical background needed.

---

## What this is about

A bank handles millions of credit and debit card numbers. The card number
itself (the industry calls it the **PAN** — Primary Account Number) is
sensitive: if it leaks, criminals can use it for fraud.

Because of that, there is a strict industry rulebook — **PCI DSS** — with
**200+ security requirements**. Any computer system that touches a real card
number has to follow those rules. Following them is expensive and slow.

## The problem

Inside a large bank, hundreds of software systems pass information to each
other all day. Card numbers get passed along with everything else — system to
system to system. Over many years this turned into a tangle:

- **No clear map.** Nobody can easily see which systems hold card numbers, or
  where those numbers came from.
- **Data spreads too far.** Card numbers reach systems that don't really need
  them.
- **Hidden exposure.** Some systems hold real card numbers without their owners
  even realizing it.
- **Cost and risk pile up.** Every system that touches a real card number must
  follow all 200+ rules.

The bank wants **fewer systems holding real card numbers**. But without a map,
nobody knows where to start.

## The fix: tokenization

There is a technique called **tokenization**. It swaps a real card number for a
stand-in code called a **CRN**. The CRN looks similar but is **useless to a
thief** — you cannot make a payment with it.

Here is the key idea. If you do that swap at the system where card numbers
**first enter** the bank — the **"true source"** — then every system further
down the line only ever receives the harmless CRN. Those downstream systems no
longer hold real card numbers, so the 200+ rules **no longer apply to them**.

**Fix the source → many systems become safe at once.**

## What PCI DataFlow does

PCI DataFlow is a web tool — think of it as a **map and a planner**. It:

1. Reads six data exports the bank already keeps.
2. Draws a **map** of how card data flows between systems.
3. **Scores the risk** — how exposed the bank is right now.
4. Finds the **true source** systems.
5. Lets you test **"what if we tokenized these systems?"** and instantly shows
   how many systems would become safe.
6. **Flags systems** that have card numbers but were never recorded as having
   them.

## The headline finding

- **1,976** systems currently hold real card numbers.
- But only **160** are true sources. The other **1,816** have card numbers
  *only because the data was passed to them*.
- Tokenize those **160 source systems** and roughly **94.5%** of the risk goes
  away — over 1,800 systems could stop following the expensive rulebook.

## What it does **not** do

It does not change any real system and does not move any real data. It does not
perform the tokenization itself. It is a **decision-support tool**: it shows the
bank exactly where to act, so the real work can be aimed at the right places.

---
*For the technical detail, see [README.md](README.md) and
[docs/INTERPRETATION.md](docs/INTERPRETATION.md).*
