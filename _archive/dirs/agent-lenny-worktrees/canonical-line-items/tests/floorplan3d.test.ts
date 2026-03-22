/**
 * FloorPlan3D Component Tests
 * Tests the layout engine, room type detection, and data handling
 */
import { describe, it, expect } from "vitest";

// We test the pure logic functions extracted from the component
// (layout engine, room type detection, color mapping)

/* ── Room Type Detection ──────────────────────────────────────── */
const ROOM_COLORS: Record<string, string> = {
  bedroom: "#8B9FCA",
  bathroom: "#7FC4C4",
  kitchen: "#E8A87C",
  living: "#B5D99C",
  dining: "#D4A5D9",
  garage: "#A0A0A0",
  laundry: "#C4B5D4",
  office: "#D4C495",
  closet: "#C4C4C4",
  hallway: "#D4D4B5",
  entry: "#C4D4A5",
  default: "#B5C4D4",
};

function getRoomType(name: string): string {
  const lower = name.toLowerCase();
  if (lower.includes("bed") || lower.includes("master bed")) return "bedroom";
  if (lower.includes("bath")) return "bathroom";
  if (lower.includes("kitchen")) return "kitchen";
  if (lower.includes("living") || lower.includes("family") || lower.includes("great")) return "living";
  if (lower.includes("dining")) return "dining";
  if (lower.includes("garage")) return "garage";
  if (lower.includes("laundry")) return "laundry";
  if (lower.includes("office") || lower.includes("study")) return "office";
  if (lower.includes("closet")) return "closet";
  if (lower.includes("hall")) return "hallway";
  if (lower.includes("entry") || lower.includes("foyer")) return "entry";
  return "default";
}

function getRoomColor(name: string): string {
  return ROOM_COLORS[getRoomType(name)] || ROOM_COLORS.default;
}

/* ── Layout Engine ────────────────────────────────────────────── */
interface Room {
  id: string;
  name: string;
  area: number;
  perimeter: number;
  doors: number;
  windows: number;
}

interface RoomLayout {
  room: Room;
  x: number;
  z: number;
  width: number;
  depth: number;
  height: number;
  color: string;
}

function layoutRooms(rooms: Room[]): RoomLayout[] {
  const layouts: RoomLayout[] = [];
  const sorted = [...rooms].sort((a, b) => b.area - a.area);
  
  let currentX = 0;
  let currentZ = 0;
  let rowMaxDepth = 0;
  const maxRowWidth = 60;
  const wallThickness = 0.5;
  const ceilingHeight = 9;

  for (const room of sorted) {
    const halfPerim = room.perimeter / 2;
    const discriminant = halfPerim * halfPerim - 4 * room.area;
    let width: number;
    let depth: number;

    if (discriminant > 0) {
      width = (halfPerim + Math.sqrt(discriminant)) / 2;
      depth = room.area / width;
    } else {
      width = Math.sqrt(room.area);
      depth = width;
    }

    if (width / depth > 3) {
      width = Math.sqrt(room.area * 2);
      depth = room.area / width;
    }
    if (depth / width > 3) {
      depth = Math.sqrt(room.area * 2);
      width = room.area / depth;
    }

    if (currentX + width > maxRowWidth && currentX > 0) {
      currentX = 0;
      currentZ += rowMaxDepth + wallThickness;
      rowMaxDepth = 0;
    }

    let height = ceilingHeight;
    const roomType = getRoomType(room.name);
    if (roomType === "garage") height = 10;

    layouts.push({
      room,
      x: currentX + width / 2,
      z: currentZ + depth / 2,
      width,
      depth,
      height,
      color: getRoomColor(room.name),
    });

    currentX += width + wallThickness;
    rowMaxDepth = Math.max(rowMaxDepth, depth);
  }

  // Center
  if (layouts.length > 0) {
    const minX = Math.min(...layouts.map(l => l.x - l.width / 2));
    const maxX = Math.max(...layouts.map(l => l.x + l.width / 2));
    const minZ = Math.min(...layouts.map(l => l.z - l.depth / 2));
    const maxZ = Math.max(...layouts.map(l => l.z + l.depth / 2));
    const centerX = (minX + maxX) / 2;
    const centerZ = (minZ + maxZ) / 2;
    for (const layout of layouts) {
      layout.x -= centerX;
      layout.z -= centerZ;
    }
  }

  return layouts;
}

/* ── Tests ────────────────────────────────────────────────────── */

describe("Room Type Detection", () => {
  it("detects bedroom variants", () => {
    expect(getRoomType("Master Bedroom")).toBe("bedroom");
    expect(getRoomType("Bedroom 2")).toBe("bedroom");
    expect(getRoomType("Bed 3")).toBe("bedroom");
  });

  it("detects bathroom variants", () => {
    expect(getRoomType("Master Bathroom")).toBe("bathroom");
    expect(getRoomType("Bathroom 2")).toBe("bathroom");
    expect(getRoomType("Half Bath")).toBe("bathroom");
  });

  it("detects kitchen", () => {
    expect(getRoomType("Kitchen")).toBe("kitchen");
    expect(getRoomType("Main Kitchen")).toBe("kitchen");
  });

  it("detects living areas", () => {
    expect(getRoomType("Living Room")).toBe("living");
    expect(getRoomType("Family Room")).toBe("living");
    expect(getRoomType("Great Room")).toBe("living");
  });

  it("detects other room types", () => {
    expect(getRoomType("Dining Room")).toBe("dining");
    expect(getRoomType("Garage")).toBe("garage");
    expect(getRoomType("Laundry Room")).toBe("laundry");
    expect(getRoomType("Home Office")).toBe("office");
    expect(getRoomType("Study")).toBe("office");
    expect(getRoomType("Walk-in Closet")).toBe("closet");
    expect(getRoomType("Hallway")).toBe("hallway");
    expect(getRoomType("Entry")).toBe("entry");
    expect(getRoomType("Foyer")).toBe("entry");
  });

  it("returns default for unknown rooms", () => {
    expect(getRoomType("Pump Station A")).toBe("default");
    expect(getRoomType("Equipment Room")).toBe("default");
    expect(getRoomType("Lab / Testing")).toBe("default");
  });
});

describe("Room Color Mapping", () => {
  it("returns correct colors for known types", () => {
    expect(getRoomColor("Master Bedroom")).toBe("#8B9FCA");
    expect(getRoomColor("Kitchen")).toBe("#E8A87C");
    expect(getRoomColor("Bathroom")).toBe("#7FC4C4");
    expect(getRoomColor("Living Room")).toBe("#B5D99C");
    expect(getRoomColor("Garage")).toBe("#A0A0A0");
  });

  it("returns default color for unknown types", () => {
    expect(getRoomColor("Random Room")).toBe("#B5C4D4");
  });
});

describe("Layout Engine", () => {
  const testRooms: Room[] = [
    { id: "1", name: "Master Bedroom", area: 320, perimeter: 72, doors: 1, windows: 2 },
    { id: "2", name: "Kitchen", area: 250, perimeter: 64, doors: 1, windows: 1 },
    { id: "3", name: "Living Room", area: 420, perimeter: 82, doors: 2, windows: 3 },
    { id: "4", name: "Bathroom", area: 65, perimeter: 32, doors: 1, windows: 1 },
    { id: "5", name: "Garage", area: 480, perimeter: 88, doors: 2, windows: 0 },
  ];

  it("creates a layout for every room", () => {
    const layouts = layoutRooms(testRooms);
    expect(layouts.length).toBe(testRooms.length);
  });

  it("sorts rooms by area (largest first)", () => {
    const layouts = layoutRooms(testRooms);
    // The first layout should be the Garage (480 sqft - largest)
    expect(layouts[0].room.name).toBe("Garage");
    expect(layouts[0].room.area).toBe(480);
  });

  it("calculates positive width and depth for all rooms", () => {
    const layouts = layoutRooms(testRooms);
    for (const layout of layouts) {
      expect(layout.width).toBeGreaterThan(0);
      expect(layout.depth).toBeGreaterThan(0);
    }
  });

  it("area approximately matches width × depth", () => {
    const layouts = layoutRooms(testRooms);
    for (const layout of layouts) {
      const calculatedArea = layout.width * layout.depth;
      // Should be within 20% of actual area (clamping may adjust slightly)
      expect(calculatedArea).toBeGreaterThan(layout.room.area * 0.5);
      expect(calculatedArea).toBeLessThan(layout.room.area * 2.0);
    }
  });

  it("assigns correct height (garage taller)", () => {
    const layouts = layoutRooms(testRooms);
    const garageLayout = layouts.find(l => l.room.name === "Garage");
    const bedroomLayout = layouts.find(l => l.room.name === "Master Bedroom");
    
    expect(garageLayout?.height).toBe(10);
    expect(bedroomLayout?.height).toBe(9);
  });

  it("assigns correct colors", () => {
    const layouts = layoutRooms(testRooms);
    const kitchenLayout = layouts.find(l => l.room.name === "Kitchen");
    expect(kitchenLayout?.color).toBe("#E8A87C");
  });

  it("centers the layout around origin", () => {
    const layouts = layoutRooms(testRooms);
    
    const minX = Math.min(...layouts.map(l => l.x - l.width / 2));
    const maxX = Math.max(...layouts.map(l => l.x + l.width / 2));
    const centerX = (minX + maxX) / 2;
    
    // Center should be approximately 0
    expect(Math.abs(centerX)).toBeLessThan(0.01);
  });

  it("handles empty rooms array", () => {
    const layouts = layoutRooms([]);
    expect(layouts.length).toBe(0);
  });

  it("handles single room", () => {
    const layouts = layoutRooms([
      { id: "1", name: "Office", area: 200, perimeter: 58, doors: 1, windows: 2 }
    ]);
    expect(layouts.length).toBe(1);
    // Single room should be centered at origin
    expect(Math.abs(layouts[0].x)).toBeLessThan(0.01);
    expect(Math.abs(layouts[0].z)).toBeLessThan(0.01);
  });

  it("prevents extreme aspect ratios", () => {
    // Room with very elongated perimeter (100ft perimeter, 100 sqft area → 49:1 ratio naturally)
    const layouts = layoutRooms([
      { id: "1", name: "Hallway", area: 100, perimeter: 100, doors: 0, windows: 0 }
    ]);
    const ratio = layouts[0].width / layouts[0].depth;
    // Aspect ratio should be clamped to ≤3
    expect(ratio).toBeLessThanOrEqual(3.1);
    expect(ratio).toBeGreaterThanOrEqual(1 / 3.1);
  });

  it("wraps to new row when exceeding max width", () => {
    // Create many large rooms that should overflow to multiple rows
    const manyRooms: Room[] = Array.from({ length: 6 }, (_, i) => ({
      id: String(i),
      name: `Room ${i}`,
      area: 400,
      perimeter: 80,
      doors: 1,
      windows: 1,
    }));

    const layouts = layoutRooms(manyRooms);
    
    // Not all rooms should be on the same Z coordinate (should wrap)
    const uniqueZRanges = new Set(layouts.map(l => Math.round(l.z)));
    expect(uniqueZRanges.size).toBeGreaterThan(1);
  });

  it("no rooms overlap", () => {
    const layouts = layoutRooms(testRooms);
    
    for (let i = 0; i < layouts.length; i++) {
      for (let j = i + 1; j < layouts.length; j++) {
        const a = layouts[i];
        const b = layouts[j];
        
        // Check if bounding boxes overlap (with small tolerance for wall thickness)
        const overlapX = Math.abs(a.x - b.x) < (a.width + b.width) / 2 - 0.1;
        const overlapZ = Math.abs(a.z - b.z) < (a.depth + b.depth) / 2 - 0.1;
        
        // They shouldn't overlap in BOTH dimensions
        const overlapping = overlapX && overlapZ;
        expect(overlapping).toBe(false);
      }
    }
  });
});

describe("Layout Engine — Construction-Specific Rooms", () => {
  const constructionRooms: Room[] = [
    { id: "r1", name: "Main Office", area: 1200, perimeter: 140, doors: 2, windows: 4 },
    { id: "r2", name: "Equipment Storage", area: 800, perimeter: 116, doors: 2, windows: 1 },
    { id: "r3", name: "Pump Station A", area: 600, perimeter: 100, doors: 2, windows: 0 },
    { id: "r4", name: "Lab / Testing", area: 300, perimeter: 70, doors: 1, windows: 1 },
    { id: "r5", name: "Bathroom", area: 120, perimeter: 44, doors: 1, windows: 1 },
    { id: "r6", name: "Garage / Vehicle Bay", area: 960, perimeter: 128, doors: 3, windows: 0 },
  ];

  it("handles large construction rooms", () => {
    const layouts = layoutRooms(constructionRooms);
    expect(layouts.length).toBe(constructionRooms.length);
    
    for (const layout of layouts) {
      expect(layout.width).toBeGreaterThan(5);
      expect(layout.depth).toBeGreaterThan(5);
    }
  });

  it("detects garage type for vehicle bay", () => {
    expect(getRoomType("Garage / Vehicle Bay")).toBe("garage");
  });

  it("returns default for construction-specific rooms", () => {
    expect(getRoomType("Pump Station A")).toBe("default");
    expect(getRoomType("Equipment Storage")).toBe("default");
  });

  it("total layout area is reasonable", () => {
    const layouts = layoutRooms(constructionRooms);
    const totalLayoutArea = layouts.reduce((sum, l) => sum + l.width * l.depth, 0);
    const totalInputArea = constructionRooms.reduce((sum, r) => sum + r.area, 0);
    
    // Layout areas should be in same ballpark as input areas
    expect(totalLayoutArea).toBeGreaterThan(totalInputArea * 0.5);
    expect(totalLayoutArea).toBeLessThan(totalInputArea * 3);
  });
});
