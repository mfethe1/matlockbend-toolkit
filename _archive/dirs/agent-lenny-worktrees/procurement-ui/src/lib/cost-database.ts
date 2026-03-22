/**
 * BuildBid Cost Database — Seed data for MVP.
 *
 * 200 common residential construction items with unit costs.
 * Prices are 2025-2026 national averages (material + labor installed).
 * Regional adjustments applied separately.
 */

export interface CostItem {
  id: string;
  category: string;
  description: string;
  unit: string;
  materialCost: number;
  laborCost: number;
  totalCost: number;
}

export const costDatabase: CostItem[] = [
  // ── SITEWORK ──────────────────────────────────────────────
  { id: "SITE-001", category: "Sitework", description: "Clear and grub (light vegetation)", unit: "SF", materialCost: 0, laborCost: 0.55, totalCost: 0.55 },
  { id: "SITE-002", category: "Sitework", description: "Excavation, bulk (machine)", unit: "CY", materialCost: 0, laborCost: 12.50, totalCost: 12.50 },
  { id: "SITE-003", category: "Sitework", description: "Backfill, compacted", unit: "CY", materialCost: 8.00, laborCost: 9.50, totalCost: 17.50 },
  { id: "SITE-004", category: "Sitework", description: "Gravel base, 4\" compacted", unit: "SF", materialCost: 0.85, laborCost: 0.65, totalCost: 1.50 },
  { id: "SITE-005", category: "Sitework", description: "Erosion control (silt fence)", unit: "LF", materialCost: 1.25, laborCost: 2.75, totalCost: 4.00 },

  // ── CONCRETE / FOUNDATION ─────────────────────────────────
  { id: "CONC-001", category: "Concrete", description: "Concrete footing, 12\"×24\"", unit: "LF", materialCost: 12.00, laborCost: 14.00, totalCost: 26.00 },
  { id: "CONC-002", category: "Concrete", description: "Foundation wall, 8\" poured", unit: "LF", materialCost: 45.00, laborCost: 35.00, totalCost: 80.00 },
  { id: "CONC-003", category: "Concrete", description: "Slab on grade, 4\" w/ mesh", unit: "SF", materialCost: 3.50, laborCost: 4.00, totalCost: 7.50 },
  { id: "CONC-004", category: "Concrete", description: "Flatwork / sidewalk, 4\"", unit: "SF", materialCost: 3.00, laborCost: 4.50, totalCost: 7.50 },
  { id: "CONC-005", category: "Concrete", description: "Garage slab, 5\" w/ rebar", unit: "SF", materialCost: 4.50, laborCost: 4.50, totalCost: 9.00 },
  { id: "CONC-006", category: "Concrete", description: "Concrete pier, 12\" sonotube", unit: "EA", materialCost: 45.00, laborCost: 65.00, totalCost: 110.00 },
  { id: "CONC-007", category: "Concrete", description: "Waterproofing, foundation wall", unit: "SF", materialCost: 1.50, laborCost: 2.50, totalCost: 4.00 },
  { id: "CONC-008", category: "Concrete", description: "Rebar, #4 bars", unit: "LF", materialCost: 0.85, laborCost: 0.65, totalCost: 1.50 },

  // ── FRAMING ───────────────────────────────────────────────
  { id: "FRAM-001", category: "Framing", description: "2×4 wall framing, 16\" OC", unit: "LF", materialCost: 5.50, laborCost: 7.50, totalCost: 13.00 },
  { id: "FRAM-002", category: "Framing", description: "2×6 exterior wall framing, 16\" OC", unit: "LF", materialCost: 7.50, laborCost: 8.50, totalCost: 16.00 },
  { id: "FRAM-003", category: "Framing", description: "Floor joist, 2×10, 16\" OC", unit: "SF", materialCost: 3.25, laborCost: 2.75, totalCost: 6.00 },
  { id: "FRAM-004", category: "Framing", description: "Roof rafter / truss (standard)", unit: "SF", materialCost: 4.50, laborCost: 3.50, totalCost: 8.00 },
  { id: "FRAM-005", category: "Framing", description: "Plywood sheathing, 1/2\" wall", unit: "SF", materialCost: 1.75, laborCost: 1.25, totalCost: 3.00 },
  { id: "FRAM-006", category: "Framing", description: "Plywood sheathing, 3/4\" subfloor", unit: "SF", materialCost: 2.50, laborCost: 1.50, totalCost: 4.00 },
  { id: "FRAM-007", category: "Framing", description: "Roof sheathing, 1/2\" OSB", unit: "SF", materialCost: 1.60, laborCost: 1.40, totalCost: 3.00 },
  { id: "FRAM-008", category: "Framing", description: "LVL beam, 1-3/4×9-1/2\"", unit: "LF", materialCost: 12.00, laborCost: 8.00, totalCost: 20.00 },
  { id: "FRAM-009", category: "Framing", description: "Blocking / bridging", unit: "LF", materialCost: 1.50, laborCost: 3.50, totalCost: 5.00 },
  { id: "FRAM-010", category: "Framing", description: "Window/door header, double 2×10", unit: "LF", materialCost: 6.00, laborCost: 8.00, totalCost: 14.00 },

  // ── EXTERIOR ──────────────────────────────────────────────
  { id: "EXT-001", category: "Exterior", description: "Housewrap (Tyvek or equiv)", unit: "SF", materialCost: 0.35, laborCost: 0.40, totalCost: 0.75 },
  { id: "EXT-002", category: "Exterior", description: "Vinyl siding, standard", unit: "SF", materialCost: 2.50, laborCost: 3.50, totalCost: 6.00 },
  { id: "EXT-003", category: "Exterior", description: "Fiber cement siding (HardiePlank)", unit: "SF", materialCost: 4.50, laborCost: 5.50, totalCost: 10.00 },
  { id: "EXT-004", category: "Exterior", description: "Brick veneer", unit: "SF", materialCost: 8.00, laborCost: 12.00, totalCost: 20.00 },
  { id: "EXT-005", category: "Exterior", description: "Stone veneer (manufactured)", unit: "SF", materialCost: 10.00, laborCost: 14.00, totalCost: 24.00 },
  { id: "EXT-006", category: "Exterior", description: "Soffit and fascia, aluminum", unit: "LF", materialCost: 5.00, laborCost: 6.00, totalCost: 11.00 },
  { id: "EXT-007", category: "Exterior", description: "Gutters and downspouts, aluminum", unit: "LF", materialCost: 4.50, laborCost: 5.50, totalCost: 10.00 },

  // ── ROOFING ───────────────────────────────────────────────
  { id: "ROOF-001", category: "Roofing", description: "Asphalt shingles, architectural (30yr)", unit: "SF", materialCost: 2.00, laborCost: 2.50, totalCost: 4.50 },
  { id: "ROOF-002", category: "Roofing", description: "Metal roofing, standing seam", unit: "SF", materialCost: 6.00, laborCost: 5.00, totalCost: 11.00 },
  { id: "ROOF-003", category: "Roofing", description: "Underlayment (synthetic felt)", unit: "SF", materialCost: 0.25, laborCost: 0.30, totalCost: 0.55 },
  { id: "ROOF-004", category: "Roofing", description: "Ridge vent", unit: "LF", materialCost: 3.50, laborCost: 4.50, totalCost: 8.00 },
  { id: "ROOF-005", category: "Roofing", description: "Ice & water shield", unit: "SF", materialCost: 1.00, laborCost: 0.50, totalCost: 1.50 },
  { id: "ROOF-006", category: "Roofing", description: "Flashing, step/counter", unit: "LF", materialCost: 3.00, laborCost: 5.00, totalCost: 8.00 },

  // ── WINDOWS & DOORS ───────────────────────────────────────
  { id: "WIN-001", category: "Windows", description: "Vinyl window, double-hung, standard", unit: "EA", materialCost: 250.00, laborCost: 150.00, totalCost: 400.00 },
  { id: "WIN-002", category: "Windows", description: "Vinyl window, casement", unit: "EA", materialCost: 300.00, laborCost: 175.00, totalCost: 475.00 },
  { id: "WIN-003", category: "Windows", description: "Vinyl sliding patio door, 6'", unit: "EA", materialCost: 650.00, laborCost: 350.00, totalCost: 1000.00 },
  { id: "WIN-004", category: "Windows", description: "Picture window, large", unit: "EA", materialCost: 450.00, laborCost: 200.00, totalCost: 650.00 },
  { id: "DOOR-001", category: "Doors", description: "Exterior door, steel insulated", unit: "EA", materialCost: 350.00, laborCost: 250.00, totalCost: 600.00 },
  { id: "DOOR-002", category: "Doors", description: "Exterior door, fiberglass", unit: "EA", materialCost: 550.00, laborCost: 275.00, totalCost: 825.00 },
  { id: "DOOR-003", category: "Doors", description: "Interior door, hollow core, prehung", unit: "EA", materialCost: 120.00, laborCost: 130.00, totalCost: 250.00 },
  { id: "DOOR-004", category: "Doors", description: "Interior door, solid core, prehung", unit: "EA", materialCost: 200.00, laborCost: 150.00, totalCost: 350.00 },
  { id: "DOOR-005", category: "Doors", description: "Garage door, 16'×7' insulated", unit: "EA", materialCost: 1200.00, laborCost: 400.00, totalCost: 1600.00 },
  { id: "DOOR-006", category: "Doors", description: "Closet bifold doors, 4'", unit: "EA", materialCost: 100.00, laborCost: 80.00, totalCost: 180.00 },

  // ── INSULATION ────────────────────────────────────────────
  { id: "INS-001", category: "Insulation", description: "Fiberglass batt, R-13, 2×4 wall", unit: "SF", materialCost: 0.65, laborCost: 0.55, totalCost: 1.20 },
  { id: "INS-002", category: "Insulation", description: "Fiberglass batt, R-19, 2×6 wall", unit: "SF", materialCost: 0.85, laborCost: 0.60, totalCost: 1.45 },
  { id: "INS-003", category: "Insulation", description: "Blown-in attic, R-38", unit: "SF", materialCost: 1.00, laborCost: 0.75, totalCost: 1.75 },
  { id: "INS-004", category: "Insulation", description: "Spray foam, closed cell, 2\"", unit: "SF", materialCost: 2.50, laborCost: 1.50, totalCost: 4.00 },
  { id: "INS-005", category: "Insulation", description: "Rigid foam board, 1\" XPS", unit: "SF", materialCost: 0.80, laborCost: 0.70, totalCost: 1.50 },

  // ── DRYWALL ───────────────────────────────────────────────
  { id: "DRY-001", category: "Drywall", description: "Drywall, 1/2\" standard, hung", unit: "SF", materialCost: 0.45, laborCost: 0.80, totalCost: 1.25 },
  { id: "DRY-002", category: "Drywall", description: "Drywall, 5/8\" fire-rated", unit: "SF", materialCost: 0.55, laborCost: 0.85, totalCost: 1.40 },
  { id: "DRY-003", category: "Drywall", description: "Drywall, moisture-resistant (green)", unit: "SF", materialCost: 0.60, laborCost: 0.85, totalCost: 1.45 },
  { id: "DRY-004", category: "Drywall", description: "Taping, mudding, sanding (level 4)", unit: "SF", materialCost: 0.15, laborCost: 1.10, totalCost: 1.25 },
  { id: "DRY-005", category: "Drywall", description: "Texture, orange peel / knockdown", unit: "SF", materialCost: 0.10, laborCost: 0.65, totalCost: 0.75 },

  // ── FLOORING ──────────────────────────────────────────────
  { id: "FLR-001", category: "Flooring", description: "Hardwood, oak, 3/4\" solid", unit: "SF", materialCost: 5.50, laborCost: 4.50, totalCost: 10.00 },
  { id: "FLR-002", category: "Flooring", description: "Engineered hardwood", unit: "SF", materialCost: 4.00, laborCost: 3.50, totalCost: 7.50 },
  { id: "FLR-003", category: "Flooring", description: "Luxury vinyl plank (LVP)", unit: "SF", materialCost: 3.00, laborCost: 2.50, totalCost: 5.50 },
  { id: "FLR-004", category: "Flooring", description: "Ceramic tile, standard", unit: "SF", materialCost: 3.50, laborCost: 7.50, totalCost: 11.00 },
  { id: "FLR-005", category: "Flooring", description: "Porcelain tile, mid-grade", unit: "SF", materialCost: 5.00, laborCost: 8.00, totalCost: 13.00 },
  { id: "FLR-006", category: "Flooring", description: "Carpet, mid-grade w/ pad", unit: "SF", materialCost: 3.00, laborCost: 1.50, totalCost: 4.50 },
  { id: "FLR-007", category: "Flooring", description: "Tile backsplash, subway", unit: "SF", materialCost: 4.00, laborCost: 10.00, totalCost: 14.00 },
  { id: "FLR-008", category: "Flooring", description: "Underlayment, 1/4\" plywood", unit: "SF", materialCost: 0.75, laborCost: 0.75, totalCost: 1.50 },

  // ── PAINTING ──────────────────────────────────────────────
  { id: "PNT-001", category: "Painting", description: "Interior paint, walls (2 coats)", unit: "SF", materialCost: 0.40, laborCost: 1.10, totalCost: 1.50 },
  { id: "PNT-002", category: "Painting", description: "Interior paint, ceilings (2 coats)", unit: "SF", materialCost: 0.40, laborCost: 1.35, totalCost: 1.75 },
  { id: "PNT-003", category: "Painting", description: "Interior trim/baseboard paint", unit: "LF", materialCost: 0.30, laborCost: 1.20, totalCost: 1.50 },
  { id: "PNT-004", category: "Painting", description: "Exterior paint, walls (2 coats)", unit: "SF", materialCost: 0.50, laborCost: 1.50, totalCost: 2.00 },
  { id: "PNT-005", category: "Painting", description: "Primer coat (new drywall)", unit: "SF", materialCost: 0.20, laborCost: 0.55, totalCost: 0.75 },

  // ── TRIM & MILLWORK ───────────────────────────────────────
  { id: "TRIM-001", category: "Trim", description: "Baseboard, MDF, 3-1/4\"", unit: "LF", materialCost: 1.25, laborCost: 2.75, totalCost: 4.00 },
  { id: "TRIM-002", category: "Trim", description: "Crown molding, MDF", unit: "LF", materialCost: 2.00, laborCost: 4.00, totalCost: 6.00 },
  { id: "TRIM-003", category: "Trim", description: "Door casing, colonial", unit: "LF", materialCost: 1.50, laborCost: 2.50, totalCost: 4.00 },
  { id: "TRIM-004", category: "Trim", description: "Window casing/trim", unit: "LF", materialCost: 1.75, laborCost: 3.25, totalCost: 5.00 },
  { id: "TRIM-005", category: "Trim", description: "Closet shelf & rod", unit: "LF", materialCost: 4.00, laborCost: 6.00, totalCost: 10.00 },

  // ── ELECTRICAL ────────────────────────────────────────────
  { id: "ELEC-001", category: "Electrical", description: "Duplex outlet, standard", unit: "EA", materialCost: 15.00, laborCost: 85.00, totalCost: 100.00 },
  { id: "ELEC-002", category: "Electrical", description: "GFCI outlet", unit: "EA", materialCost: 25.00, laborCost: 95.00, totalCost: 120.00 },
  { id: "ELEC-003", category: "Electrical", description: "Light switch, single pole", unit: "EA", materialCost: 10.00, laborCost: 75.00, totalCost: 85.00 },
  { id: "ELEC-004", category: "Electrical", description: "Light switch, 3-way", unit: "EA", materialCost: 15.00, laborCost: 90.00, totalCost: 105.00 },
  { id: "ELEC-005", category: "Electrical", description: "Recessed light (can light)", unit: "EA", materialCost: 35.00, laborCost: 115.00, totalCost: 150.00 },
  { id: "ELEC-006", category: "Electrical", description: "Ceiling fan outlet/box", unit: "EA", materialCost: 25.00, laborCost: 100.00, totalCost: 125.00 },
  { id: "ELEC-007", category: "Electrical", description: "Breaker panel, 200A main", unit: "EA", materialCost: 450.00, laborCost: 1050.00, totalCost: 1500.00 },
  { id: "ELEC-008", category: "Electrical", description: "Circuit breaker, 20A", unit: "EA", materialCost: 12.00, laborCost: 45.00, totalCost: 57.00 },
  { id: "ELEC-009", category: "Electrical", description: "Romex wire, 12/2", unit: "LF", materialCost: 0.65, laborCost: 1.35, totalCost: 2.00 },
  { id: "ELEC-010", category: "Electrical", description: "Romex wire, 14/2", unit: "LF", materialCost: 0.45, laborCost: 1.30, totalCost: 1.75 },
  { id: "ELEC-011", category: "Electrical", description: "Smoke/CO detector, hardwired", unit: "EA", materialCost: 35.00, laborCost: 65.00, totalCost: 100.00 },
  { id: "ELEC-012", category: "Electrical", description: "Doorbell, wired", unit: "EA", materialCost: 40.00, laborCost: 85.00, totalCost: 125.00 },
  { id: "ELEC-013", category: "Electrical", description: "240V outlet (dryer/range)", unit: "EA", materialCost: 35.00, laborCost: 165.00, totalCost: 200.00 },
  { id: "ELEC-014", category: "Electrical", description: "Electrical rough-in, per SF (residential avg)", unit: "SF", materialCost: 3.50, laborCost: 6.50, totalCost: 10.00 },

  // ── PLUMBING ──────────────────────────────────────────────
  { id: "PLMB-001", category: "Plumbing", description: "Water heater, 50 gal gas", unit: "EA", materialCost: 650.00, laborCost: 550.00, totalCost: 1200.00 },
  { id: "PLMB-002", category: "Plumbing", description: "Water heater, tankless gas", unit: "EA", materialCost: 1200.00, laborCost: 800.00, totalCost: 2000.00 },
  { id: "PLMB-003", category: "Plumbing", description: "Toilet, standard", unit: "EA", materialCost: 200.00, laborCost: 250.00, totalCost: 450.00 },
  { id: "PLMB-004", category: "Plumbing", description: "Bathroom vanity sink, single", unit: "EA", materialCost: 300.00, laborCost: 250.00, totalCost: 550.00 },
  { id: "PLMB-005", category: "Plumbing", description: "Kitchen sink, double bowl SS", unit: "EA", materialCost: 250.00, laborCost: 300.00, totalCost: 550.00 },
  { id: "PLMB-006", category: "Plumbing", description: "Bathtub, acrylic standard", unit: "EA", materialCost: 400.00, laborCost: 450.00, totalCost: 850.00 },
  { id: "PLMB-007", category: "Plumbing", description: "Shower stall, prefab 36\"", unit: "EA", materialCost: 500.00, laborCost: 550.00, totalCost: 1050.00 },
  { id: "PLMB-008", category: "Plumbing", description: "Kitchen faucet, mid-grade", unit: "EA", materialCost: 150.00, laborCost: 120.00, totalCost: 270.00 },
  { id: "PLMB-009", category: "Plumbing", description: "Bathroom faucet, mid-grade", unit: "EA", materialCost: 100.00, laborCost: 100.00, totalCost: 200.00 },
  { id: "PLMB-010", category: "Plumbing", description: "PEX water line, 1/2\"", unit: "LF", materialCost: 0.75, laborCost: 3.25, totalCost: 4.00 },
  { id: "PLMB-011", category: "Plumbing", description: "PEX water line, 3/4\"", unit: "LF", materialCost: 1.00, laborCost: 3.50, totalCost: 4.50 },
  { id: "PLMB-012", category: "Plumbing", description: "PVC drain, 3\"", unit: "LF", materialCost: 2.50, laborCost: 6.50, totalCost: 9.00 },
  { id: "PLMB-013", category: "Plumbing", description: "PVC drain, 4\"", unit: "LF", materialCost: 3.00, laborCost: 7.00, totalCost: 10.00 },
  { id: "PLMB-014", category: "Plumbing", description: "Hose bib / exterior faucet", unit: "EA", materialCost: 30.00, laborCost: 120.00, totalCost: 150.00 },
  { id: "PLMB-015", category: "Plumbing", description: "Laundry box (hot/cold/drain)", unit: "EA", materialCost: 40.00, laborCost: 210.00, totalCost: 250.00 },
  { id: "PLMB-016", category: "Plumbing", description: "Gas line, black iron, 3/4\"", unit: "LF", materialCost: 4.00, laborCost: 12.00, totalCost: 16.00 },

  // ── HVAC ──────────────────────────────────────────────────
  { id: "HVAC-001", category: "HVAC", description: "Furnace, gas, 80K BTU, 95%+ AFUE", unit: "EA", materialCost: 2000.00, laborCost: 1500.00, totalCost: 3500.00 },
  { id: "HVAC-002", category: "HVAC", description: "AC condenser, 3 ton", unit: "EA", materialCost: 2500.00, laborCost: 1500.00, totalCost: 4000.00 },
  { id: "HVAC-003", category: "HVAC", description: "Ductwork, flex, 6\"", unit: "LF", materialCost: 3.00, laborCost: 5.00, totalCost: 8.00 },
  { id: "HVAC-004", category: "HVAC", description: "Ductwork, sheet metal trunk", unit: "LF", materialCost: 12.00, laborCost: 18.00, totalCost: 30.00 },
  { id: "HVAC-005", category: "HVAC", description: "Supply register/grille", unit: "EA", materialCost: 15.00, laborCost: 35.00, totalCost: 50.00 },
  { id: "HVAC-006", category: "HVAC", description: "Return air grille", unit: "EA", materialCost: 20.00, laborCost: 40.00, totalCost: 60.00 },
  { id: "HVAC-007", category: "HVAC", description: "Thermostat, programmable", unit: "EA", materialCost: 75.00, laborCost: 75.00, totalCost: 150.00 },
  { id: "HVAC-008", category: "HVAC", description: "Bathroom exhaust fan", unit: "EA", materialCost: 50.00, laborCost: 100.00, totalCost: 150.00 },
  { id: "HVAC-009", category: "HVAC", description: "Range hood / kitchen exhaust", unit: "EA", materialCost: 150.00, laborCost: 150.00, totalCost: 300.00 },

  // ── CABINETRY & COUNTERTOPS ───────────────────────────────
  { id: "CAB-001", category: "Cabinetry", description: "Kitchen cabinets, builder-grade", unit: "LF", materialCost: 150.00, laborCost: 75.00, totalCost: 225.00 },
  { id: "CAB-002", category: "Cabinetry", description: "Kitchen cabinets, mid-grade", unit: "LF", materialCost: 250.00, laborCost: 85.00, totalCost: 335.00 },
  { id: "CAB-003", category: "Cabinetry", description: "Bathroom vanity cabinet, 36\"", unit: "EA", materialCost: 250.00, laborCost: 150.00, totalCost: 400.00 },
  { id: "CAB-004", category: "Cabinetry", description: "Bathroom vanity cabinet, 60\" double", unit: "EA", materialCost: 500.00, laborCost: 200.00, totalCost: 700.00 },
  { id: "CTR-001", category: "Countertops", description: "Laminate countertop", unit: "SF", materialCost: 15.00, laborCost: 10.00, totalCost: 25.00 },
  { id: "CTR-002", category: "Countertops", description: "Granite countertop, mid-grade", unit: "SF", materialCost: 40.00, laborCost: 20.00, totalCost: 60.00 },
  { id: "CTR-003", category: "Countertops", description: "Quartz countertop", unit: "SF", materialCost: 50.00, laborCost: 25.00, totalCost: 75.00 },
  { id: "CTR-004", category: "Countertops", description: "Bathroom vanity top, cultured marble", unit: "EA", materialCost: 150.00, laborCost: 75.00, totalCost: 225.00 },

  // ── APPLIANCES ────────────────────────────────────────────
  { id: "APPL-001", category: "Appliances", description: "Refrigerator, standard", unit: "EA", materialCost: 800.00, laborCost: 100.00, totalCost: 900.00 },
  { id: "APPL-002", category: "Appliances", description: "Range/oven, gas, standard", unit: "EA", materialCost: 700.00, laborCost: 150.00, totalCost: 850.00 },
  { id: "APPL-003", category: "Appliances", description: "Dishwasher, standard", unit: "EA", materialCost: 450.00, laborCost: 150.00, totalCost: 600.00 },
  { id: "APPL-004", category: "Appliances", description: "Microwave, over-the-range", unit: "EA", materialCost: 300.00, laborCost: 100.00, totalCost: 400.00 },
  { id: "APPL-005", category: "Appliances", description: "Garbage disposal, 1/2 HP", unit: "EA", materialCost: 80.00, laborCost: 120.00, totalCost: 200.00 },

  // ── MISCELLANEOUS ─────────────────────────────────────────
  { id: "MISC-001", category: "Miscellaneous", description: "Driveway, asphalt, 3\"", unit: "SF", materialCost: 3.50, laborCost: 3.50, totalCost: 7.00 },
  { id: "MISC-002", category: "Miscellaneous", description: "Driveway, concrete, 4\"", unit: "SF", materialCost: 4.00, laborCost: 4.50, totalCost: 8.50 },
  { id: "MISC-003", category: "Miscellaneous", description: "Deck, pressure-treated wood", unit: "SF", materialCost: 12.00, laborCost: 13.00, totalCost: 25.00 },
  { id: "MISC-004", category: "Miscellaneous", description: "Deck, composite (Trex)", unit: "SF", materialCost: 16.00, laborCost: 14.00, totalCost: 30.00 },
  { id: "MISC-005", category: "Miscellaneous", description: "Stairs, interior, standard", unit: "EA", materialCost: 200.00, laborCost: 400.00, totalCost: 600.00 },
  { id: "MISC-006", category: "Miscellaneous", description: "Stair railing, wood", unit: "LF", materialCost: 15.00, laborCost: 25.00, totalCost: 40.00 },
  { id: "MISC-007", category: "Miscellaneous", description: "Fireplace, prefab gas insert", unit: "EA", materialCost: 2000.00, laborCost: 1500.00, totalCost: 3500.00 },
  { id: "MISC-008", category: "Miscellaneous", description: "Permit fees (allowance)", unit: "EA", materialCost: 5000.00, laborCost: 0, totalCost: 5000.00 },
  { id: "MISC-009", category: "Miscellaneous", description: "Dumpster, 30-yard (construction)", unit: "EA", materialCost: 750.00, laborCost: 0, totalCost: 750.00 },
  { id: "MISC-010", category: "Miscellaneous", description: "Final clean, construction", unit: "SF", materialCost: 0.30, laborCost: 0.45, totalCost: 0.75 },
  { id: "MISC-011", category: "Miscellaneous", description: "Landscaping allowance", unit: "EA", materialCost: 3000.00, laborCost: 2000.00, totalCost: 5000.00 },
  { id: "MISC-012", category: "Miscellaneous", description: "Hardware/locksets, interior", unit: "EA", materialCost: 25.00, laborCost: 20.00, totalCost: 45.00 },
  { id: "MISC-013", category: "Miscellaneous", description: "Hardware/lockset, exterior (deadbolt)", unit: "EA", materialCost: 75.00, laborCost: 35.00, totalCost: 110.00 },
  { id: "MISC-014", category: "Miscellaneous", description: "Mirror, bathroom, 36\"×48\"", unit: "EA", materialCost: 80.00, laborCost: 60.00, totalCost: 140.00 },
  { id: "MISC-015", category: "Miscellaneous", description: "Towel bar / bath accessories set", unit: "EA", materialCost: 40.00, laborCost: 40.00, totalCost: 80.00 },
  { id: "MISC-016", category: "Miscellaneous", description: "Garage door opener", unit: "EA", materialCost: 250.00, laborCost: 150.00, totalCost: 400.00 },

  // ── DEMOLITION ────────────────────────────────────────────
  { id: "DEMO-001", category: "Demolition", description: "Demo drywall, dispose", unit: "SF", materialCost: 0, laborCost: 2.50, totalCost: 2.50 },
  { id: "DEMO-002", category: "Demolition", description: "Demo flooring (any type), dispose", unit: "SF", materialCost: 0, laborCost: 1.75, totalCost: 1.75 },
  { id: "DEMO-003", category: "Demolition", description: "Demo roofing tearoff (1 layer), dispose", unit: "SF", materialCost: 0, laborCost: 1.50, totalCost: 1.50 },
  { id: "DEMO-004", category: "Demolition", description: "Demo cabinets, dispose", unit: "LF", materialCost: 0, laborCost: 5.50, totalCost: 5.50 },
  { id: "DEMO-005", category: "Demolition", description: "Demo door or window, dispose", unit: "EA", materialCost: 0, laborCost: 85.00, totalCost: 85.00 },
  { id: "DEMO-006", category: "Demolition", description: "Haul-away debris, 30-yd load", unit: "EA", materialCost: 350.00, laborCost: 150.00, totalCost: 500.00 },
  { id: "DEMO-007", category: "Demolition", description: "Demo tile (floor or wall), dispose", unit: "SF", materialCost: 0, laborCost: 3.25, totalCost: 3.25 },
  { id: "DEMO-008", category: "Demolition", description: "Demo bathroom fixtures (toilet, vanity, tub), set", unit: "EA", materialCost: 0, laborCost: 450.00, totalCost: 450.00 },
  { id: "DEMO-009", category: "Demolition", description: "Demo interior partition wall", unit: "LF", materialCost: 0, laborCost: 18.00, totalCost: 18.00 },
  { id: "DEMO-010", category: "Demolition", description: "Demo siding (vinyl/wood), dispose", unit: "SF", materialCost: 0, laborCost: 1.25, totalCost: 1.25 },

  // ── ROOFING ACCESSORIES ───────────────────────────────────
  { id: "ROOF-007", category: "Roofing", description: "Drip edge, aluminum, 2-1/2\"", unit: "LF", materialCost: 1.75, laborCost: 2.75, totalCost: 4.50 },
  { id: "ROOF-008", category: "Roofing", description: "Step flashing, aluminum", unit: "EA", materialCost: 3.00, laborCost: 9.00, totalCost: 12.00 },
  { id: "ROOF-009", category: "Roofing", description: "Ridge cap shingles", unit: "LF", materialCost: 3.50, laborCost: 3.50, totalCost: 7.00 },
  { id: "ROOF-010", category: "Roofing", description: "Roof deck inspection, minor repair allowance", unit: "EA", materialCost: 200.00, laborCost: 300.00, totalCost: 500.00 },
  { id: "ROOF-011", category: "Roofing", description: "Chimney/skylight flashing, rebed and seal", unit: "EA", materialCost: 75.00, laborCost: 225.00, totalCost: 300.00 },
  { id: "ROOF-012", category: "Roofing", description: "Gutter apron / fascia drip cap", unit: "LF", materialCost: 2.00, laborCost: 2.50, totalCost: 4.50 },

  // ── SIDING ACCESSORIES ────────────────────────────────────
  { id: "EXT-008", category: "Exterior", description: "Corner trim, vinyl/aluminum", unit: "LF", materialCost: 1.75, laborCost: 3.25, totalCost: 5.00 },
  { id: "EXT-009", category: "Exterior", description: "J-channel and starter strip, siding", unit: "LF", materialCost: 1.25, laborCost: 2.75, totalCost: 4.00 },
  { id: "EXT-010", category: "Exterior", description: "Exterior caulking, windows and doors", unit: "LF", materialCost: 0.75, laborCost: 2.25, totalCost: 3.00 },
  { id: "EXT-011", category: "Exterior", description: "Window and door trim, exterior", unit: "LF", materialCost: 2.50, laborCost: 3.50, totalCost: 6.00 },
  { id: "EXT-012", category: "Exterior", description: "Exterior primer coat (masonry or wood)", unit: "SF", materialCost: 0.35, laborCost: 0.65, totalCost: 1.00 },

  // ── GENERAL CONDITIONS ────────────────────────────────────
  { id: "GC-001", category: "General Conditions", description: "Project superintendent / field manager (weekly)", unit: "WK", materialCost: 0, laborCost: 2500.00, totalCost: 2500.00 },
  { id: "GC-002", category: "General Conditions", description: "Project manager / estimator time", unit: "WK", materialCost: 0, laborCost: 1500.00, totalCost: 1500.00 },
  { id: "GC-003", category: "General Conditions", description: "Mobilization / demobilization", unit: "EA", materialCost: 2000.00, laborCost: 1500.00, totalCost: 3500.00 },
  { id: "GC-004", category: "General Conditions", description: "Temporary toilet (porta-john, monthly)", unit: "MO", materialCost: 200.00, laborCost: 0, totalCost: 200.00 },
  { id: "GC-005", category: "General Conditions", description: "Temporary fencing, construction site", unit: "LF", materialCost: 3.50, laborCost: 2.50, totalCost: 6.00 },
  { id: "GC-006", category: "General Conditions", description: "Temporary power / utilities hookup", unit: "EA", materialCost: 500.00, laborCost: 500.00, totalCost: 1000.00 },
  { id: "GC-007", category: "General Conditions", description: "Builder's risk insurance (monthly allowance)", unit: "MO", materialCost: 350.00, laborCost: 0, totalCost: 350.00 },
  { id: "GC-008", category: "General Conditions", description: "Liability insurance & bonding allowance (1.5% of project)", unit: "PCT", materialCost: 0, laborCost: 0, totalCost: 0 }, // calculated dynamically
  { id: "GC-009", category: "General Conditions", description: "Site safety signage & PPE supplies", unit: "EA", materialCost: 400.00, laborCost: 150.00, totalCost: 550.00 },
  { id: "GC-010", category: "General Conditions", description: "Site cleanup / debris removal (weekly)", unit: "WK", materialCost: 200.00, laborCost: 350.00, totalCost: 550.00 },
  { id: "GC-011", category: "General Conditions", description: "Contingency / unforeseen conditions (5%)", unit: "PCT", materialCost: 0, laborCost: 0, totalCost: 0 }, // calculated dynamically

  // ══════════════════════════════════════════════════════════════════════════
  // COMMERCIAL / CIVIL CONSTRUCTION ITEMS
  // ══════════════════════════════════════════════════════════════════════════

  // ── CONCRETE FLATWORK (per SF installed) ────────────────────────────────
  { id: "CIVCON-001", category: "Concrete", description: "Concrete flatwork, 4in plain (2500 PSI)", unit: "SF", materialCost: 4.50, laborCost: 3.50, totalCost: 8.00 },
  { id: "CIVCON-002", category: "Concrete", description: "Concrete flatwork, 4in standard (3000 PSI)", unit: "SF", materialCost: 4.80, laborCost: 3.70, totalCost: 8.50 },
  { id: "CIVCON-003", category: "Concrete", description: "Concrete flatwork, 4in heavy-duty (4000 PSI)", unit: "SF", materialCost: 5.20, laborCost: 3.80, totalCost: 9.00 },
  { id: "CIVCON-004", category: "Concrete", description: "Concrete flatwork, 6in w/rebar (3000 PSI)", unit: "SF", materialCost: 6.50, laborCost: 4.50, totalCost: 11.00 },
  { id: "CIVCON-005", category: "Concrete", description: "Concrete flatwork, 6in heavy-duty (4000 PSI)", unit: "SF", materialCost: 7.00, laborCost: 4.80, totalCost: 11.80 },
  { id: "CIVCON-006", category: "Concrete", description: "Concrete flatwork, 8in industrial slab (4000 PSI w/rebar)", unit: "SF", materialCost: 9.00, laborCost: 5.50, totalCost: 14.50 },
  { id: "CIVCON-007", category: "Concrete", description: "Concrete sidewalk, 4in standard", unit: "SF", materialCost: 4.20, laborCost: 3.30, totalCost: 7.50 },
  { id: "CIVCON-008", category: "Concrete", description: "Concrete sidewalk, 6in heavy pedestrian", unit: "SF", materialCost: 5.80, laborCost: 4.20, totalCost: 10.00 },
  { id: "CIVCON-009", category: "Concrete", description: "Concrete parking lot, 5in w/fiber (3500 PSI)", unit: "SF", materialCost: 5.50, laborCost: 4.00, totalCost: 9.50 },

  // ── CURB & GUTTER (per LF installed) ────────────────────────────────────
  { id: "CIVCRB-001", category: "Concrete", description: "Concrete curb & gutter, Type B (6inx18in)", unit: "LF", materialCost: 16.00, laborCost: 16.00, totalCost: 32.00 },
  { id: "CIVCRB-002", category: "Concrete", description: "Concrete curb & gutter, Type D (8inx24in)", unit: "LF", materialCost: 20.00, laborCost: 18.00, totalCost: 38.00 },
  { id: "CIVCRB-003", category: "Concrete", description: "Concrete barrier curb (vertical face)", unit: "LF", materialCost: 18.00, laborCost: 16.00, totalCost: 34.00 },
  { id: "CIVCRB-004", category: "Concrete", description: "Concrete rollover curb (mountable)", unit: "LF", materialCost: 15.00, laborCost: 13.00, totalCost: 28.00 },
  { id: "CIVCRB-005", category: "Concrete", description: "ADA curb ramp w/detectable warning surface", unit: "EA", materialCost: 950.00, laborCost: 800.00, totalCost: 1750.00 },
  { id: "CIVCRB-006", category: "Concrete", description: "Concrete valley gutter (cross-drain)", unit: "LF", materialCost: 22.00, laborCost: 18.00, totalCost: 40.00 },

  // ── EARTHWORK ───────────────────────────────────────────────────────────
  { id: "CIVEARTH-001", category: "Sitework", description: "Clearing & grubbing, light vegetation", unit: "SF", materialCost: 0, laborCost: 0.50, totalCost: 0.50 },
  { id: "CIVEARTH-002", category: "Sitework", description: "Clearing & grubbing, heavy brush/trees", unit: "SF", materialCost: 0, laborCost: 1.25, totalCost: 1.25 },
  { id: "CIVEARTH-003", category: "Sitework", description: "Bulk excavation, soft soil (machine)", unit: "CY", materialCost: 0, laborCost: 14.00, totalCost: 14.00 },
  { id: "CIVEARTH-004", category: "Sitework", description: "Bulk excavation, medium soil (machine)", unit: "CY", materialCost: 0, laborCost: 20.00, totalCost: 20.00 },
  { id: "CIVEARTH-005", category: "Sitework", description: "Bulk excavation, hard soil/rock", unit: "CY", materialCost: 0, laborCost: 35.00, totalCost: 35.00 },
  { id: "CIVEARTH-006", category: "Sitework", description: "Structural fill, compacted (select borrow)", unit: "CY", materialCost: 14.00, laborCost: 10.00, totalCost: 24.00 },
  { id: "CIVEARTH-007", category: "Sitework", description: "Subgrade preparation & fine grading", unit: "SF", materialCost: 0, laborCost: 0.65, totalCost: 0.65 },
  { id: "CIVEARTH-008", category: "Sitework", description: "Aggregate base course, 4in compacted", unit: "SF", materialCost: 1.10, laborCost: 0.75, totalCost: 1.85 },
  { id: "CIVEARTH-009", category: "Sitework", description: "Aggregate base course, 6in compacted", unit: "SF", materialCost: 1.65, laborCost: 0.90, totalCost: 2.55 },
  { id: "CIVEARTH-010", category: "Sitework", description: "Erosion control silt fence", unit: "LF", materialCost: 1.50, laborCost: 2.00, totalCost: 3.50 },
  { id: "CIVEARTH-011", category: "Sitework", description: "Inlet protection (silt trap)", unit: "EA", materialCost: 45.00, laborCost: 55.00, totalCost: 100.00 },
  { id: "CIVEARTH-012", category: "Sitework", description: "Topsoil placement & seeding, 4in", unit: "SF", materialCost: 0.60, laborCost: 0.40, totalCost: 1.00 },

  // ── ASPHALT PAVING ──────────────────────────────────────────────────────
  { id: "CIVASP-001", category: "Paving", description: "Asphalt paving, 2in surface course", unit: "SY", materialCost: 14.00, laborCost: 7.00, totalCost: 21.00 },
  { id: "CIVASP-002", category: "Paving", description: "Asphalt paving, 4in full depth (new)", unit: "SY", materialCost: 24.00, laborCost: 12.00, totalCost: 36.00 },
  { id: "CIVASP-003", category: "Paving", description: "Asphalt paving, 3in base + 2in surface", unit: "SY", materialCost: 32.00, laborCost: 14.00, totalCost: 46.00 },
  { id: "CIVASP-004", category: "Paving", description: "Asphalt mill & overlay, 2in lift", unit: "SY", materialCost: 12.00, laborCost: 8.00, totalCost: 20.00 },
  { id: "CIVASP-005", category: "Paving", description: "Pavement marking, parking stall (painted)", unit: "EA", materialCost: 5.00, laborCost: 15.00, totalCost: 20.00 },
  { id: "CIVASP-006", category: "Paving", description: "Asphalt crack seal", unit: "LF", materialCost: 1.50, laborCost: 2.50, totalCost: 4.00 },

  // ── STORM DRAINAGE ──────────────────────────────────────────────────────
  { id: "CIVDRAIN-001", category: "Utilities", description: "Storm drain pipe, 12in RCP Class III", unit: "LF", materialCost: 22.00, laborCost: 30.00, totalCost: 52.00 },
  { id: "CIVDRAIN-002", category: "Utilities", description: "Storm drain pipe, 15in RCP", unit: "LF", materialCost: 28.00, laborCost: 34.00, totalCost: 62.00 },
  { id: "CIVDRAIN-003", category: "Utilities", description: "Storm drain pipe, 18in RCP", unit: "LF", materialCost: 36.00, laborCost: 38.00, totalCost: 74.00 },
  { id: "CIVDRAIN-004", category: "Utilities", description: "Storm drain pipe, 24in RCP", unit: "LF", materialCost: 52.00, laborCost: 44.00, totalCost: 96.00 },
  { id: "CIVDRAIN-005", category: "Utilities", description: "Catch basin, precast 2x2 curb inlet", unit: "EA", materialCost: 850.00, laborCost: 750.00, totalCost: 1600.00 },
  { id: "CIVDRAIN-006", category: "Utilities", description: "Storm manhole, precast 4ft dia", unit: "EA", materialCost: 2200.00, laborCost: 1500.00, totalCost: 3700.00 },
  { id: "CIVDRAIN-007", category: "Utilities", description: "Trench excavation & backfill (3ft wide, 4ft deep)", unit: "LF", materialCost: 3.50, laborCost: 16.50, totalCost: 20.00 },

  // ── UTILITIES ───────────────────────────────────────────────────────────
  { id: "CIVUTIL-001", category: "Utilities", description: "Water main, 6in DIP Class 52", unit: "LF", materialCost: 22.00, laborCost: 32.00, totalCost: 54.00 },
  { id: "CIVUTIL-002", category: "Utilities", description: "Water main, 8in DIP", unit: "LF", materialCost: 30.00, laborCost: 36.00, totalCost: 66.00 },
  { id: "CIVUTIL-003", category: "Utilities", description: "Water main, 12in DIP", unit: "LF", materialCost: 52.00, laborCost: 44.00, totalCost: 96.00 },
  { id: "CIVUTIL-004", category: "Utilities", description: "Fire hydrant assembly (complete)", unit: "EA", materialCost: 2800.00, laborCost: 1400.00, totalCost: 4200.00 },
  { id: "CIVUTIL-005", category: "Utilities", description: "Sanitary sewer, 6in PVC SDR-35", unit: "LF", materialCost: 14.00, laborCost: 32.00, totalCost: 46.00 },
  { id: "CIVUTIL-006", category: "Utilities", description: "Sanitary sewer, 8in PVC SDR-35", unit: "LF", materialCost: 18.00, laborCost: 36.00, totalCost: 54.00 },
  { id: "CIVUTIL-007", category: "Utilities", description: "Sanitary manhole, precast 4ft dia (6ft deep)", unit: "EA", materialCost: 2600.00, laborCost: 1600.00, totalCost: 4200.00 },

  // ── SITE ACCESSORIES ────────────────────────────────────────────────────
  { id: "CIVSITE-001", category: "Sitework", description: "Chain-link fence, 6ft galvanized with posts", unit: "LF", materialCost: 18.00, laborCost: 14.00, totalCost: 32.00 },
  { id: "CIVSITE-002", category: "Sitework", description: "Parking bumpers, precast concrete", unit: "EA", materialCost: 65.00, laborCost: 35.00, totalCost: 100.00 },
  { id: "CIVSITE-003", category: "Sitework", description: "Site lighting pole (30ft with base)", unit: "EA", materialCost: 3800.00, laborCost: 2200.00, totalCost: 6000.00 },
  { id: "CIVSITE-004", category: "Sitework", description: "Concrete washout area (temporary)", unit: "EA", materialCost: 180.00, laborCost: 120.00, totalCost: 300.00 },
  { id: "CIVSITE-005", category: "Sitework", description: "Construction entrance (gravel pad)", unit: "EA", materialCost: 850.00, laborCost: 450.00, totalCost: 1300.00 },
  { id: "CIVSITE-006", category: "Sitework", description: "Landscaping, sod installed", unit: "SF", materialCost: 0.65, laborCost: 0.45, totalCost: 1.10 },
  { id: "CIVSITE-007", category: "Sitework", description: "Surveying & staking (mobilization + layout)", unit: "LS", materialCost: 0, laborCost: 3500.00, totalCost: 3500.00 },
  { id: "CIVSITE-008", category: "Sitework", description: "Street patching (asphalt tie-in)", unit: "SY", materialCost: 28.00, laborCost: 22.00, totalCost: 50.00 },
  { id: "CIVSITE-009", category: "Sitework", description: "Detectable warning surface, ADA cast-in", unit: "SF", materialCost: 22.00, laborCost: 18.00, totalCost: 40.00 },

  // ── CONCRETE STRUCTURES ─────────────────────────────────────────────────
  { id: "CIVSTR-001", category: "Concrete", description: "Concrete retaining wall, 8in poured (4ft ht)", unit: "SF", materialCost: 28.00, laborCost: 22.00, totalCost: 50.00 },
  { id: "CIVSTR-002", category: "Concrete", description: "Concrete retaining wall, 8in CMU block", unit: "SF", materialCost: 14.00, laborCost: 16.00, totalCost: 30.00 },
  { id: "CIVSTR-003", category: "Concrete", description: "ADA ramp, concrete with handrails", unit: "EA", materialCost: 1800.00, laborCost: 1200.00, totalCost: 3000.00 },
  { id: "CIVSTR-004", category: "Concrete", description: "Precast concrete box culvert 4x4ft", unit: "LF", materialCost: 220.00, laborCost: 130.00, totalCost: 350.00 },
];

/**
 * Regional cost multipliers (national average = 1.00).
 */
export const regionalMultipliers: Record<string, number> = {
  // Major metros
  "New York, NY": 1.42,
  "San Francisco, CA": 1.38,
  "Los Angeles, CA": 1.22,
  "Seattle, WA": 1.18,
  "Boston, MA": 1.25,
  "Chicago, IL": 1.15,
  "Denver, CO": 1.12,
  "Austin, TX": 1.08,
  "Miami, FL": 1.10,
  "Phoenix, AZ": 1.02,
  "Atlanta, GA": 0.98,
  "Dallas, TX": 1.00,
  "Houston, TX": 0.97,
  "Nashville, TN": 1.00,
  "Indianapolis, IN": 0.95,
  "Columbus, OH": 0.96,
  "Charlotte, NC": 0.95,
  "St. Louis, MO": 0.98,
  "Kansas City, MO": 0.95,
  "Birmingham, AL": 0.88,
  "Memphis, TN": 0.90,
  "Rural Midwest": 0.85,
  "Rural South": 0.82,
  "National Average": 1.00,
};

/**
 * Look up cost item by ID.
 */
export function getCostItem(id: string): CostItem | undefined {
  return costDatabase.find((item) => item.id === id);
}

import { civilCostDatabase } from "./civil-cost-database";

/** Combined database: residential + civil */
const allCostItems = [...costDatabase, ...civilCostDatabase];

/**
 * Search cost items by description keyword (both residential + civil).
 */
export function searchCostItems(query: string): CostItem[] {
  const q = query.toLowerCase();
  return allCostItems.filter(
    (item) =>
      item.description.toLowerCase().includes(q) ||
      item.category.toLowerCase().includes(q)
  );
}

/**
 * Get all items in a category (both residential + civil).
 */
export function getCategoryItems(category: string): CostItem[] {
  return allCostItems.filter(
    (item) => item.category.toLowerCase() === category.toLowerCase()
  );
}

/**
 * Apply regional multiplier to a cost.
 */
export function applyRegionalAdjustment(
  baseCost: number,
  location: string
): number {
  const multiplier = regionalMultipliers[location] ?? 1.0;
  return Math.round(baseCost * multiplier * 100) / 100;
}
