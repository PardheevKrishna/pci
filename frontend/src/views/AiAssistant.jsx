// AI Assistant — placeholder chat shell.
//
// Replies are canned; to wire a real model, replace the body of `send()` with
// a call to an in-network endpoint (e.g. POST /api/ask) — see
// docs/AI_ROADMAP.md for the proposed surface and data-residency rules.
import { useEffect, useRef, useState } from "react";
import { Card, InfoTip } from "../ui.jsx";

const SUGGESTIONS = [
  "Which systems distribute clear PAN to the most others?",
  "What would tokenizing PCOZ accomplish?",
  "Which non-PCI systems are leaking PAN in Splunk?",
  "Trace lineage from SE0P to LCRB",
  "Summarise the top change signals",
];

const PLACEHOLDER_REPLY =
`I'm not yet connected to an AI model.

Once an in-network AI endpoint (Wells Fargo Tachyon / Copilot) is wired into POST /api/ask, this is where the assistant's grounded answer will appear — using the live PCI graph, risk model and recommendation engine, with citations to the underlying data.

For now: open the Graph Explorer, Tokenization Simulator, or Leakage & Signals tabs to answer this manually with full traceability.`;

export default function AiAssistant() {
  const [messages, setMessages] = useState([
    {
      who: "assistant",
      text:
        "Hi — I'll be your PCI DataFlow assistant.\n\nAsk me about systems, lineage, leakage or what-if tokenization scenarios. I'll answer using the live graph and risk model.\n\nThe AI endpoint isn't connected yet, so right now I respond with a placeholder — the chat shell is ready to wire up to an in-network model later.",
    },
  ]);
  const [input, setInput] = useState("");
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages]);

  const send = (text) => {
    const q = (text ?? input).trim();
    if (!q) return;
    setMessages((m) => [
      ...m,
      { who: "user", text: q },
      { who: "assistant", text: PLACEHOLDER_REPLY },
    ]);
    setInput("");
    // TODO: replace the placeholder above with:
    //   api.ask(q).then(reply => setMessages(m => [...m, {who:"assistant", text:reply}]))
    // once an in-network /api/ask endpoint is available.
  };

  return (
    <div className="view">
      <div className="view-head">
        <h1>
          AI Assistant
          <InfoTip text="A natural-language layer over the PCI model. Will use a Wells Fargo-sanctioned in-network model (Tachyon / Copilot) so data never leaves the network — see docs/AI_ROADMAP.md." />
        </h1>
        <p>
          Ask questions about PCI data flow, systems, leakage and tokenization.
          UI shell only — the AI endpoint is not yet wired.
        </p>
      </div>

      <Card className="chat-graph" accent>
        <div className="chat-banner">
          🔌 <b>Not yet connected.</b> This page is a chat UI ready for an
          in-network AI endpoint (see <span className="mono">docs/AI_ROADMAP.md</span>).
          Replies are placeholders until <span className="mono">POST /api/ask</span> is wired.
        </div>

        <div className="chat-messages">
          {messages.map((m, i) => (
            <div key={i} className={`chat-msg ${m.who}`}>
              <div className="meta">{m.who === "user" ? "You" : "Assistant"}</div>
              {m.text}
            </div>
          ))}
          <div ref={endRef} />
        </div>

        <div className="chat-suggestions" style={{ padding: "4px 14px 0" }}>
          {SUGGESTIONS.map((s) => (
            <button
              key={s}
              className="chat-suggestion"
              type="button"
              onClick={() => send(s)}
            >
              {s}
            </button>
          ))}
        </div>

        <form
          className="chat-input"
          onSubmit={(e) => {
            e.preventDefault();
            send();
          }}
        >
          <input
            className="input"
            placeholder="Ask about PCI systems, flows, leakage or tokenization…"
            value={input}
            onChange={(e) => setInput(e.target.value)}
          />
          <button type="submit" className="btn btn-primary" disabled={!input.trim()}>
            Send
          </button>
        </form>
      </Card>
    </div>
  );
}
