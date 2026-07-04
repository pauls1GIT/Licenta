import type { ModuleNode, ModuleStatus } from "@/stores/learningPlanStore";

// -- constants --------------------------------------------------------------
const NODE_W  = 220;
const NODE_H  = 110;
const H_GAP   = 48;
const V_GAP   = 96;
const CANVAS_PAD = 32;

export interface NodeLayout {
  id:  string;
  x:   number;
  y:   number;
  w:   number;
  h:   number;
}

export interface GraphLayout {
  nodes:      Record<string, NodeLayout>;
  canvasW:    number;
  canvasH:    number;
  edges:      Array<{ from: string; to: string }>;
}

// -- topological depth assignment ------------------------------------------
function computeDepths(modules: ModuleNode[]): Record<string, number> {
  const byId: Record<string, ModuleNode> = {};
  for (const m of modules) byId[m.id] = m;

  const depth: Record<string, number> = {};

  function visit(id: string): number {
    if (depth[id] !== undefined) return depth[id];
    const mod = byId[id];
    if (!mod || mod.prerequisites.length === 0) {
      depth[id] = 0;
      return 0;
    }
    const d = Math.max(...mod.prerequisites.map(visit)) + 1;
    depth[id] = d;
    return d;
  }

  for (const m of modules) visit(m.id);
  return depth;
}

// -- public ------------------------------------------------------------------
export function buildLayout(modules: ModuleNode[]): GraphLayout {
  if (modules.length === 0) {
    return { nodes: {}, canvasW: 0, canvasH: 0, edges: [] };
  }

  const depths  = computeDepths(modules);
  const maxTier = Math.max(...Object.values(depths));

  // Group ids by tier
  const tiers: string[][] = Array.from({ length: maxTier + 1 }, () => []);
  for (const m of modules) tiers[depths[m.id]].push(m.id);

  // Max width across all tiers (for centering)
  const maxTierW = Math.max(...tiers.map((t) => t.length * (NODE_W + H_GAP) - H_GAP));

  const nodeLayouts: Record<string, NodeLayout> = {};

  for (let tier = 0; tier <= maxTier; tier++) {
    const ids   = tiers[tier];
    const rowW  = ids.length * (NODE_W + H_GAP) - H_GAP;
    const startX = CANVAS_PAD + (maxTierW - rowW) / 2;

    ids.forEach((id, i) => {
      nodeLayouts[id] = {
        id,
        x: startX + i * (NODE_W + H_GAP),
        y: CANVAS_PAD + tier * (NODE_H + V_GAP),
        w: NODE_W,
        h: NODE_H,
      };
    });
  }

  const canvasW = maxTierW + CANVAS_PAD * 2;
  const canvasH = (maxTier + 1) * (NODE_H + V_GAP) - V_GAP + CANVAS_PAD * 2;

  // Collect edges
  const edges: Array<{ from: string; to: string }> = [];
  for (const m of modules) {
    for (const prereq of m.prerequisites) {
      edges.push({ from: prereq, to: m.id });
    }
  }

  return { nodes: nodeLayouts, canvasW, canvasH, edges };
}

// -- edge path helper --------------------------------------------------------
export function edgePath(from: NodeLayout, to: NodeLayout): string {
  const x1 = from.x + from.w / 2;
  const y1 = from.y + from.h;
  const x2 = to.x + to.w / 2;
  const y2 = to.y;
  const cy = (y1 + y2) / 2;
  return `M ${x1} ${y1} C ${x1} ${cy}, ${x2} ${cy}, ${x2} ${y2}`;
}

// -- status helpers ----------------------------------------------------------
export const STATUS_LABELS: Record<ModuleStatus, string> = {
  LOCKED:      "Locked",
  AVAILABLE:   "Available",
  IN_PROGRESS: "In Progress",
  COMPLETED:   "Completed",
};

