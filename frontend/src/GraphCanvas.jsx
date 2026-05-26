// Cytoscape wrapper for the PCI data-flow graph.
//
// One Cytoscape instance is created once and kept alive; switching views just
// swaps elements and re-runs the layered layout, so it stays fast.
import { useEffect, useRef } from "react";
import cytoscape from "cytoscape";
import dagre from "cytoscape-dagre";
import fcose from "cytoscape-fcose";

cytoscape.use(dagre);
cytoscape.use(fcose);

const STYLE = [
  {
    selector: "node",
    style: {
      "background-color": "#8aa896",
      label: "data(id)",
      color: "#2c2c2c",
      "font-size": 10,
      "font-weight": 700,
      "min-zoomed-font-size": 9,
      "text-valign": "bottom",
      "text-margin-y": 4,
      "text-background-color": "#ffffff",
      "text-background-opacity": 0.85,
      "text-background-padding": 2,
      width: "mapData(influence, 0, 100, 26, 76)",
      height: "mapData(influence, 0, 100, 26, 76)",
      "border-width": 2,
      "border-color": "#ffffff",
    },
  },
  { selector: 'node[scope_class="source"]', style: { "background-color": "#d71e28" } },
  { selector: 'node[scope_class="downstream"]', style: { "background-color": "#e8833a" } },
  { selector: 'node[scope_class="clean"]', style: { "background-color": "#7faa8c" } },
  { selector: "node[?is_leak]", style: { "border-color": "#f2a900", "border-width": 4 } },
  { selector: "node.sel", style: { "border-color": "#1a1a1a", "border-width": 4 } },
  { selector: "node.dim", style: { opacity: 0.16 } },
  {
    selector: "edge",
    style: {
      width: 1.6,
      "line-color": "#cdcac3",
      "target-arrow-color": "#cdcac3",
      "target-arrow-shape": "triangle",
      "arrow-scale": 0.85,
      "curve-style": "bezier",
      opacity: 0.85,
    },
  },
  {
    selector: "edge[?clear_pan]",
    style: { "line-color": "#e98c90", "target-arrow-color": "#e98c90" },
  },
  { selector: 'edge[confidence="inferred"]', style: { "line-style": "dashed" } },
  {
    selector: "edge[?back_edge]",
    style: { "line-style": "dotted", "line-color": "#f2a900", "target-arrow-color": "#f2a900" },
  },
  {
    selector: "edge.hl",
    style: {
      "line-color": "#d71e28",
      "target-arrow-color": "#d71e28",
      width: 3,
      opacity: 1,
      "z-index": 99,
    },
  },
  { selector: "edge.dim", style: { opacity: 0.08 } },
];

const DAGRE_LAYOUT = {
  name: "dagre",
  rankDir: "LR",
  nodeSep: 28,
  rankSep: 100,
  edgeSep: 14,
  animate: false,
};

// dagre is slow + ugly for thousands of nodes; fcose handles big graphs well
const FCOSE_LAYOUT = {
  name: "fcose",
  quality: "default",
  animate: false,
  randomize: true,
  nodeSeparation: 65,
  idealEdgeLength: 65,
  nodeRepulsion: 6500,
};

function pickLayout(nNodes) {
  if (nNodes > 250) return { ...FCOSE_LAYOUT, quality: nNodes > 1200 ? "draft" : "default" };
  return DAGRE_LAYOUT;
}

export default function GraphCanvas({ nodes, edges, onNodeClick, selectedId }) {
  const boxRef = useRef(null);
  const cyRef = useRef(null);
  const cbRef = useRef(onNodeClick);
  cbRef.current = onNodeClick;

  // create the instance once
  useEffect(() => {
    const cy = cytoscape({
      container: boxRef.current,
      elements: [],
      style: STYLE,
      wheelSensitivity: 0.25,
      minZoom: 0.1,
      maxZoom: 3,
    });
    cy.on("tap", "node", (e) => cbRef.current && cbRef.current(e.target.id()));
    cyRef.current = cy;
    const ro = new ResizeObserver(() => cy.resize());
    ro.observe(boxRef.current);
    return () => {
      ro.disconnect();
      cy.destroy();
    };
  }, []);

  // swap elements + re-layout when the data changes
  useEffect(() => {
    const cy = cyRef.current;
    if (!cy || !nodes) return;
    cy.batch(() => {
      cy.elements().remove();
      cy.add([
        ...nodes.map((n) => ({ data: { ...n } })),
        ...edges.map((e) => ({ data: { ...e, id: `${e.source}__${e.target}` } })),
      ]);
    });
    if (nodes.length) {
      const layout = cy.layout(pickLayout(nodes.length));
      layout.one("layoutstop", () => cy.fit(undefined, 36));
      layout.run();
    }
  }, [nodes, edges]);

  // selection highlight (no re-layout)
  useEffect(() => {
    const cy = cyRef.current;
    if (!cy) return;
    cy.batch(() => {
      cy.elements().removeClass("sel hl dim");
      const n = selectedId ? cy.$id(selectedId) : null;
      if (n && n.length) {
        const hood = n.closedNeighborhood();
        cy.elements().not(hood).addClass("dim");
        n.addClass("sel");
        n.connectedEdges().addClass("hl").removeClass("dim");
      }
    });
  }, [selectedId, nodes]);

  return <div ref={boxRef} className="graph-box" />;
}
