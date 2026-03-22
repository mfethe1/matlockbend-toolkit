/**
 * Procedural 3D Scene Generator — converts extracted room/estimate data
 * into a structured 3D scene definition that Three.js can render.
 *
 * This is the bridge between our extraction pipeline and the 3D viewer.
 * No external ML model needed — pure geometry from our existing data.
 *
 * Architecture:
 *   Extraction result (rooms + dimensions) → SceneDefinition → Three.js renderer
 */

export interface SceneRoom {
  id: string;
  name: string;
  /** X position in the scene (feet from origin) */
  x: number;
  /** Z position in the scene (feet from origin) */
  z: number;
  /** Width in feet */
  width: number;
  /** Depth in feet */
  depth: number;
  /** Wall height in feet (default 9) */
  height: number;
  /** Area in sqft */
  area: number;
  /** Cost of this room's line items */
  cost: number;
  /** Cost per sqft (for heatmap coloring) */
  costPerSqft: number;
  /** Line item IDs associated with this room */
  lineItemIds: string[];
  /** Color for the floor based on cost (heatmap) */
  floorColor: string;
}

export interface SceneWall {
  start: [number, number];
  end: [number, number];
  height: number;
  isExterior: boolean;
}

export interface ScenePipe {
  start: [number, number, number];
  end: [number, number, number];
  diameter: number; // inches
  material: "PVC" | "DIP" | "RCP" | "copper";
  label: string;
}

export interface SceneDefinition {
  rooms: SceneRoom[];
  walls: SceneWall[];
  pipes: ScenePipe[];
  /** Overall bounding box */
  bounds: { minX: number; maxX: number; minZ: number; maxZ: number };
  /** Project metadata */
  projectName: string;
  projectDomain: string;
  totalCost: number;
}

// ── Cost → Color Mapping ───────────────────────────────────────────────────

function costToColor(costPerSqft: number, domain: string): string {
  // Color scale: green (cheap) → yellow (average) → red (expensive)
  const thresholds = domain === "civil"
    ? { low: 50, mid: 150, high: 300 }
    : domain === "commercial"
    ? { low: 100, mid: 200, high: 400 }
    : { low: 80, mid: 150, high: 250 }; // residential

  if (costPerSqft <= thresholds.low) return "#4ade80"; // green
  if (costPerSqft <= thresholds.mid) return "#facc15"; // yellow
  if (costPerSqft <= thresholds.high) return "#fb923c"; // orange
  return "#ef4444"; // red
}

// ── Room Layout Algorithm ──────────────────────────────────────────────────

/**
 * Simple packing algorithm: arranges rooms in an L-shape or grid layout.
 * For a real product we'd use constraint-based layout, but this is enough
 * for a compelling demo.
 */
function layoutRooms(
  rooms: Array<{ name: string; area: number; dimensions?: string }>,
  lineItems: any[],
  domain: string
): SceneRoom[] {
  const result: SceneRoom[] = [];
  let cursorX = 0;
  let cursorZ = 0;
  let rowMaxDepth = 0;
  const maxRowWidth = 60; // feet before wrapping

  for (let i = 0; i < rooms.length; i++) {
    const room = rooms[i];
    const area = room.area || 100;

    // Parse dimensions if available ("10x12" format)
    let width: number, depth: number;
    const dimMatch = room.dimensions?.match(/(\d+)\s*[x×]\s*(\d+)/i);
    if (dimMatch) {
      width = parseInt(dimMatch[1]);
      depth = parseInt(dimMatch[2]);
    } else {
      // Approximate from area with golden-ratio-ish proportions
      width = Math.ceil(Math.sqrt(area * 1.2));
      depth = Math.ceil(area / width);
    }

    // Wrap to next row if too wide
    if (cursorX + width > maxRowWidth && cursorX > 0) {
      cursorZ += rowMaxDepth + 2; // 2ft gap between rows
      cursorX = 0;
      rowMaxDepth = 0;
    }

    // Calculate cost for this room from line items
    const roomNameLower = room.name.toLowerCase();
    const roomItems = lineItems.filter((li: any) =>
      li.description?.toLowerCase().includes(roomNameLower) ||
      li.category?.toLowerCase().includes(roomNameLower)
    );
    const roomCost = roomItems.reduce((s: number, li: any) => s + (li.totalCost ?? 0), 0);
    const costPerSqft = area > 0 ? roomCost / area : 0;

    result.push({
      id: `room-${i}`,
      name: room.name,
      x: cursorX,
      z: cursorZ,
      width,
      depth,
      height: 9,
      area,
      cost: roomCost,
      costPerSqft,
      lineItemIds: roomItems.map((li: any) => li.id),
      floorColor: costToColor(costPerSqft, domain),
    });

    cursorX += width + 1; // 1ft wall thickness
    rowMaxDepth = Math.max(rowMaxDepth, depth);
  }

  return result;
}

// ── Wall Generation ────────────────────────────────────────────────────────

function generateWalls(rooms: SceneRoom[]): SceneWall[] {
  const walls: SceneWall[] = [];

  for (const room of rooms) {
    const { x, z, width, depth, height } = room;

    // Four walls per room
    walls.push(
      { start: [x, z], end: [x + width, z], height, isExterior: true },
      { start: [x + width, z], end: [x + width, z + depth], height, isExterior: true },
      { start: [x + width, z + depth], end: [x, z + depth], height, isExterior: true },
      { start: [x, z + depth], end: [x, z], height, isExterior: true }
    );
  }

  return walls;
}

// ── Civil Project: Pipe Layout ─────────────────────────────────────────────

function generatePipes(lineItems: any[]): ScenePipe[] {
  const pipes: ScenePipe[] = [];
  let pipeZ = 0;

  for (const item of lineItems) {
    const desc = (item.description ?? "").toLowerCase();

    // Detect pipe items
    let diameter = 8; // default
    let material: ScenePipe["material"] = "PVC";

    if (desc.includes("6")) diameter = 6;
    if (desc.includes("8")) diameter = 8;
    if (desc.includes("12")) diameter = 12;
    if (desc.includes("15")) diameter = 15;
    if (desc.includes("18")) diameter = 18;
    if (desc.includes("24")) diameter = 24;

    if (desc.includes("dip")) material = "DIP";
    if (desc.includes("rcp")) material = "RCP";
    if (desc.includes("copper")) material = "copper";

    const isPipe = desc.includes("sewer") || desc.includes("pipe") ||
                   desc.includes("main") || desc.includes("lateral") ||
                   desc.includes("drain") || desc.includes("water main");

    if (isPipe && item.quantity > 0) {
      const length = Math.min(item.quantity, 500); // cap visual length
      const depthFt = desc.includes("depth") ? 8 : 5; // rough depth estimate

      pipes.push({
        start: [0, -depthFt, pipeZ],
        end: [length / 10, -depthFt, pipeZ], // scale down for viewability
        diameter,
        material,
        label: `${diameter}" ${material} — ${item.quantity} ${item.unit}`,
      });

      pipeZ += 3; // spacing between pipes
    }

    // Detect manholes
    if (desc.includes("manhole") && item.quantity > 0) {
      for (let m = 0; m < Math.min(item.quantity, 10); m++) {
        pipes.push({
          start: [(m * 30) / 10, -2, pipeZ],
          end: [(m * 30) / 10, 0, pipeZ],
          diameter: 48,
          material: "RCP",
          label: `MH-${m + 1}`,
        });
      }
      pipeZ += 5;
    }
  }

  return pipes;
}

// ── Main Generator ─────────────────────────────────────────────────────────

/**
 * Generate a 3D scene definition from estimate data.
 *
 * For residential/commercial: generates room layout with cost heatmap.
 * For civil: generates pipe layout with manholes and crossings.
 */
export function generateScene(estimateData: any): SceneDefinition {
  const domain = estimateData.project_domain ?? "residential";
  const rooms = estimateData.rooms ?? [];
  const lineItems = (estimateData.lineItems ?? []).filter((i: any) => !i.nicExcluded);

  if (domain === "civil") {
    // Civil projects: show pipe layout instead of rooms
    const pipes = generatePipes(lineItems);

    return {
      rooms: [],
      walls: [],
      pipes,
      bounds: {
        minX: 0,
        maxX: 100,
        minZ: 0,
        maxZ: pipes.length * 5,
      },
      projectName: estimateData.projectName ?? "Civil Project",
      projectDomain: domain,
      totalCost: estimateData.total ?? 0,
    };
  }

  // Residential/commercial: room layout with heatmap
  const sceneRooms = layoutRooms(rooms, lineItems, domain);
  const walls = generateWalls(sceneRooms);

  // Calculate bounds
  const allX = sceneRooms.flatMap(r => [r.x, r.x + r.width]);
  const allZ = sceneRooms.flatMap(r => [r.z, r.z + r.depth]);

  return {
    rooms: sceneRooms,
    walls,
    pipes: [],
    bounds: {
      minX: Math.min(0, ...allX),
      maxX: Math.max(10, ...allX),
      minZ: Math.min(0, ...allZ),
      maxZ: Math.max(10, ...allZ),
    },
    projectName: estimateData.projectName ?? "Project",
    projectDomain: domain,
    totalCost: estimateData.total ?? 0,
  };
}
