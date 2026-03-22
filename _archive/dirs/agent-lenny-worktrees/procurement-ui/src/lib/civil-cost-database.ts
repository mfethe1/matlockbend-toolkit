/**
 * BuildBid Civil/Utility/Site Development Cost Database
 * 
 * Covers: sanitary sewer, storm sewer, water main, roads/paving,
 * earthwork, erosion control, utilities, site lighting, landscaping,
 * and general conditions for civil/site development projects.
 *
 * Prices are 2025-2026 national averages (material + labor installed).
 * Sources: RS Means, BLS PPI, industry bid data.
 */

import type { CostItem } from "./cost-database";

export const civilCostDatabase: CostItem[] = [
  // ── SANITARY SEWER ────────────────────────────────────────
  { id: "SAN-001", category: "Sanitary Sewer", description: "8\" PVC SDR26 gravity sewer pipe", unit: "LF", materialCost: 18.00, laborCost: 32.00, totalCost: 50.00 },
  { id: "SAN-002", category: "Sanitary Sewer", description: "10\" PVC SDR26 gravity sewer pipe", unit: "LF", materialCost: 24.00, laborCost: 36.00, totalCost: 60.00 },
  { id: "SAN-003", category: "Sanitary Sewer", description: "12\" PVC SDR26 gravity sewer pipe", unit: "LF", materialCost: 32.00, laborCost: 42.00, totalCost: 74.00 },
  { id: "SAN-004", category: "Sanitary Sewer", description: "15\" PVC gravity sewer pipe", unit: "LF", materialCost: 45.00, laborCost: 50.00, totalCost: 95.00 },
  { id: "SAN-005", category: "Sanitary Sewer", description: "4\" PVC sewer lateral", unit: "LF", materialCost: 10.00, laborCost: 20.00, totalCost: 30.00 },
  { id: "SAN-006", category: "Sanitary Sewer", description: "6\" PVC sewer lateral", unit: "LF", materialCost: 14.00, laborCost: 24.00, totalCost: 38.00 },
  { id: "SAN-007", category: "Sanitary Sewer", description: "Precast manhole, 4' dia, 0-6' deep", unit: "EA", materialCost: 2800.00, laborCost: 2200.00, totalCost: 5000.00 },
  { id: "SAN-008", category: "Sanitary Sewer", description: "Precast manhole, 4' dia, 6-10' deep", unit: "EA", materialCost: 3500.00, laborCost: 3000.00, totalCost: 6500.00 },
  { id: "SAN-009", category: "Sanitary Sewer", description: "Precast manhole, 4' dia, 10-15' deep", unit: "EA", materialCost: 4500.00, laborCost: 4000.00, totalCost: 8500.00 },
  { id: "SAN-010", category: "Sanitary Sewer", description: "Precast manhole, 5' dia, 15-20' deep", unit: "EA", materialCost: 6000.00, laborCost: 5500.00, totalCost: 11500.00 },
  { id: "SAN-011", category: "Sanitary Sewer", description: "Manhole frame and cover (traffic rated)", unit: "EA", materialCost: 650.00, laborCost: 250.00, totalCost: 900.00 },
  { id: "SAN-012", category: "Sanitary Sewer", description: "Jack and bore, 8\" steel casing", unit: "LF", materialCost: 120.00, laborCost: 180.00, totalCost: 300.00 },
  { id: "SAN-013", category: "Sanitary Sewer", description: "Jack and bore, 12\" steel casing", unit: "LF", materialCost: 160.00, laborCost: 240.00, totalCost: 400.00 },
  { id: "SAN-014", category: "Sanitary Sewer", description: "Sewer cleanout, 4\"", unit: "EA", materialCost: 200.00, laborCost: 300.00, totalCost: 500.00 },
  { id: "SAN-015", category: "Sanitary Sewer", description: "Trench excavation and backfill (pipe zone)", unit: "LF", materialCost: 5.00, laborCost: 15.00, totalCost: 20.00 },
  { id: "SAN-016", category: "Sanitary Sewer", description: "Pipe bedding, crushed stone", unit: "LF", materialCost: 4.00, laborCost: 6.00, totalCost: 10.00 },
  { id: "SAN-017", category: "Sanitary Sewer", description: "TV inspection / CCTV", unit: "LF", materialCost: 0, laborCost: 3.50, totalCost: 3.50 },
  { id: "SAN-018", category: "Sanitary Sewer", description: "Air/vacuum release valve", unit: "EA", materialCost: 3000.00, laborCost: 1500.00, totalCost: 4500.00 },

  // ── STORM SEWER / DRAINAGE ────────────────────────────────
  { id: "STM-001", category: "Storm Sewer", description: "15\" RCP storm sewer pipe", unit: "LF", materialCost: 20.00, laborCost: 30.00, totalCost: 50.00 },
  { id: "STM-002", category: "Storm Sewer", description: "18\" RCP storm sewer pipe", unit: "LF", materialCost: 28.00, laborCost: 35.00, totalCost: 63.00 },
  { id: "STM-003", category: "Storm Sewer", description: "24\" RCP storm sewer pipe", unit: "LF", materialCost: 38.00, laborCost: 42.00, totalCost: 80.00 },
  { id: "STM-004", category: "Storm Sewer", description: "30\" RCP storm sewer pipe", unit: "LF", materialCost: 52.00, laborCost: 53.00, totalCost: 105.00 },
  { id: "STM-005", category: "Storm Sewer", description: "36\" RCP storm sewer pipe", unit: "LF", materialCost: 68.00, laborCost: 62.00, totalCost: 130.00 },
  { id: "STM-006", category: "Storm Sewer", description: "48\" RCP storm sewer pipe", unit: "LF", materialCost: 110.00, laborCost: 90.00, totalCost: 200.00 },
  { id: "STM-007", category: "Storm Sewer", description: "Catch basin / inlet, precast", unit: "EA", materialCost: 2200.00, laborCost: 1800.00, totalCost: 4000.00 },
  { id: "STM-008", category: "Storm Sewer", description: "Junction box, precast", unit: "EA", materialCost: 3000.00, laborCost: 2500.00, totalCost: 5500.00 },
  { id: "STM-009", category: "Storm Sewer", description: "Headwall / endwall, concrete", unit: "EA", materialCost: 2500.00, laborCost: 2000.00, totalCost: 4500.00 },
  { id: "STM-010", category: "Storm Sewer", description: "Riprap, Class A (12\" thick)", unit: "SY", materialCost: 25.00, laborCost: 20.00, totalCost: 45.00 },
  { id: "STM-011", category: "Storm Sewer", description: "Detention pond excavation", unit: "CY", materialCost: 0, laborCost: 8.00, totalCost: 8.00 },
  { id: "STM-012", category: "Storm Sewer", description: "Detention pond outlet structure", unit: "EA", materialCost: 8000.00, laborCost: 7000.00, totalCost: 15000.00 },
  { id: "STM-013", category: "Storm Sewer", description: "Flared end section, 18\"", unit: "EA", materialCost: 400.00, laborCost: 300.00, totalCost: 700.00 },

  // ── WATER MAIN ────────────────────────────────────────────
  { id: "WTR-001", category: "Water Main", description: "6\" DIP water main", unit: "LF", materialCost: 22.00, laborCost: 28.00, totalCost: 50.00 },
  { id: "WTR-002", category: "Water Main", description: "8\" DIP water main", unit: "LF", materialCost: 30.00, laborCost: 35.00, totalCost: 65.00 },
  { id: "WTR-003", category: "Water Main", description: "12\" DIP water main", unit: "LF", materialCost: 48.00, laborCost: 47.00, totalCost: 95.00 },
  { id: "WTR-004", category: "Water Main", description: "16\" DIP water main", unit: "LF", materialCost: 72.00, laborCost: 58.00, totalCost: 130.00 },
  { id: "WTR-005", category: "Water Main", description: "Fire hydrant assembly (complete)", unit: "EA", materialCost: 3500.00, laborCost: 2500.00, totalCost: 6000.00 },
  { id: "WTR-006", category: "Water Main", description: "Gate valve, 6\"", unit: "EA", materialCost: 800.00, laborCost: 600.00, totalCost: 1400.00 },
  { id: "WTR-007", category: "Water Main", description: "Gate valve, 8\"", unit: "EA", materialCost: 1200.00, laborCost: 800.00, totalCost: 2000.00 },
  { id: "WTR-008", category: "Water Main", description: "Gate valve, 12\"", unit: "EA", materialCost: 2400.00, laborCost: 1200.00, totalCost: 3600.00 },
  { id: "WTR-009", category: "Water Main", description: "Water service, 1\" copper (to meter)", unit: "EA", materialCost: 600.00, laborCost: 900.00, totalCost: 1500.00 },
  { id: "WTR-010", category: "Water Main", description: "Water meter pit, 1\"", unit: "EA", materialCost: 400.00, laborCost: 350.00, totalCost: 750.00 },
  { id: "WTR-011", category: "Water Main", description: "Tee, cross, bend fittings (avg)", unit: "EA", materialCost: 350.00, laborCost: 250.00, totalCost: 600.00 },
  { id: "WTR-012", category: "Water Main", description: "Thrust block, concrete", unit: "EA", materialCost: 150.00, laborCost: 200.00, totalCost: 350.00 },

  // ── ROADS / PAVING ────────────────────────────────────────
  { id: "ROAD-001", category: "Roads & Paving", description: "Subgrade preparation, 12\" depth", unit: "SY", materialCost: 2.00, laborCost: 4.00, totalCost: 6.00 },
  { id: "ROAD-002", category: "Roads & Paving", description: "Aggregate base, 8\" GAB", unit: "SY", materialCost: 6.00, laborCost: 4.00, totalCost: 10.00 },
  { id: "ROAD-003", category: "Roads & Paving", description: "Asphalt paving, 2\" binder course", unit: "SY", materialCost: 8.00, laborCost: 5.00, totalCost: 13.00 },
  { id: "ROAD-004", category: "Roads & Paving", description: "Asphalt paving, 1.5\" surface course", unit: "SY", materialCost: 7.00, laborCost: 4.50, totalCost: 11.50 },
  { id: "ROAD-005", category: "Roads & Paving", description: "Concrete curb and gutter, std", unit: "LF", materialCost: 12.00, laborCost: 18.00, totalCost: 30.00 },
  { id: "ROAD-006", category: "Roads & Paving", description: "Concrete sidewalk, 4\"", unit: "SF", materialCost: 3.50, laborCost: 4.50, totalCost: 8.00 },
  { id: "ROAD-007", category: "Roads & Paving", description: "Concrete driveway apron, 6\"", unit: "SF", materialCost: 5.00, laborCost: 5.50, totalCost: 10.50 },
  { id: "ROAD-008", category: "Roads & Paving", description: "ADA ramp, detectable warning", unit: "EA", materialCost: 800.00, laborCost: 1200.00, totalCost: 2000.00 },
  { id: "ROAD-009", category: "Roads & Paving", description: "Traffic signage, regulatory", unit: "EA", materialCost: 250.00, laborCost: 200.00, totalCost: 450.00 },
  { id: "ROAD-010", category: "Roads & Paving", description: "Pavement striping, 4\" thermoplastic", unit: "LF", materialCost: 1.00, laborCost: 1.50, totalCost: 2.50 },
  { id: "ROAD-011", category: "Roads & Paving", description: "Tack coat", unit: "SY", materialCost: 0.50, laborCost: 0.50, totalCost: 1.00 },

  // ── EARTHWORK / GRADING ───────────────────────────────────
  { id: "ERTH-001", category: "Earthwork", description: "Clear and grub (heavy)", unit: "AC", materialCost: 0, laborCost: 4500.00, totalCost: 4500.00 },
  { id: "ERTH-002", category: "Earthwork", description: "Mass excavation (cut)", unit: "CY", materialCost: 0, laborCost: 6.50, totalCost: 6.50 },
  { id: "ERTH-003", category: "Earthwork", description: "Fill, on-site (compacted)", unit: "CY", materialCost: 0, laborCost: 5.50, totalCost: 5.50 },
  { id: "ERTH-004", category: "Earthwork", description: "Import fill, delivered & compacted", unit: "CY", materialCost: 12.00, laborCost: 8.00, totalCost: 20.00 },
  { id: "ERTH-005", category: "Earthwork", description: "Fine grading / finish grade", unit: "SY", materialCost: 0, laborCost: 2.50, totalCost: 2.50 },
  { id: "ERTH-006", category: "Earthwork", description: "Rock excavation (blasting)", unit: "CY", materialCost: 5.00, laborCost: 35.00, totalCost: 40.00 },
  { id: "ERTH-007", category: "Earthwork", description: "Topsoil stripping and stockpile", unit: "CY", materialCost: 0, laborCost: 4.50, totalCost: 4.50 },
  { id: "ERTH-008", category: "Earthwork", description: "Topsoil respread, 4\" depth", unit: "SY", materialCost: 2.00, laborCost: 2.50, totalCost: 4.50 },
  { id: "ERTH-009", category: "Earthwork", description: "Dewatering (wellpoints)", unit: "DAY", materialCost: 500.00, laborCost: 800.00, totalCost: 1300.00 },

  // ── EROSION CONTROL ───────────────────────────────────────
  { id: "EROS-001", category: "Erosion Control", description: "Silt fence", unit: "LF", materialCost: 1.50, laborCost: 2.50, totalCost: 4.00 },
  { id: "EROS-002", category: "Erosion Control", description: "Construction entrance, 50' rock pad", unit: "EA", materialCost: 3000.00, laborCost: 2000.00, totalCost: 5000.00 },
  { id: "EROS-003", category: "Erosion Control", description: "Inlet protection", unit: "EA", materialCost: 100.00, laborCost: 150.00, totalCost: 250.00 },
  { id: "EROS-004", category: "Erosion Control", description: "Check dam, rock", unit: "EA", materialCost: 400.00, laborCost: 350.00, totalCost: 750.00 },
  { id: "EROS-005", category: "Erosion Control", description: "Erosion control blanket", unit: "SY", materialCost: 1.50, laborCost: 1.50, totalCost: 3.00 },
  { id: "EROS-006", category: "Erosion Control", description: "Hydroseeding", unit: "SY", materialCost: 0.60, laborCost: 0.40, totalCost: 1.00 },
  { id: "EROS-007", category: "Erosion Control", description: "Sediment basin (temporary)", unit: "EA", materialCost: 5000.00, laborCost: 4000.00, totalCost: 9000.00 },
  { id: "EROS-008", category: "Erosion Control", description: "SWPPP preparation", unit: "LS", materialCost: 0, laborCost: 5000.00, totalCost: 5000.00 },

  // ── SITE ELECTRICAL / LIGHTING ────────────────────────────
  { id: "SELT-001", category: "Site Electrical", description: "Street light pole, 30' aluminum", unit: "EA", materialCost: 3500.00, laborCost: 2500.00, totalCost: 6000.00 },
  { id: "SELT-002", category: "Site Electrical", description: "LED street light fixture", unit: "EA", materialCost: 1200.00, laborCost: 400.00, totalCost: 1600.00 },
  { id: "SELT-003", category: "Site Electrical", description: "Underground conduit, 2\" PVC", unit: "LF", materialCost: 4.00, laborCost: 8.00, totalCost: 12.00 },
  { id: "SELT-004", category: "Site Electrical", description: "Pull box, traffic-rated", unit: "EA", materialCost: 600.00, laborCost: 400.00, totalCost: 1000.00 },
  { id: "SELT-005", category: "Site Electrical", description: "Electrical service pedestal", unit: "EA", materialCost: 2000.00, laborCost: 1500.00, totalCost: 3500.00 },

  // ── LANDSCAPING / RESTORATION ─────────────────────────────
  { id: "LAND-001", category: "Landscaping", description: "Sodding (Bermuda)", unit: "SY", materialCost: 3.50, laborCost: 2.00, totalCost: 5.50 },
  { id: "LAND-002", category: "Landscaping", description: "Deciduous tree, 2\" cal, B&B", unit: "EA", materialCost: 350.00, laborCost: 150.00, totalCost: 500.00 },
  { id: "LAND-003", category: "Landscaping", description: "Evergreen tree, 6' height", unit: "EA", materialCost: 250.00, laborCost: 100.00, totalCost: 350.00 },
  { id: "LAND-004", category: "Landscaping", description: "Shrub, 3 gal container", unit: "EA", materialCost: 35.00, laborCost: 25.00, totalCost: 60.00 },
  { id: "LAND-005", category: "Landscaping", description: "Mulch, 3\" depth", unit: "SY", materialCost: 4.00, laborCost: 2.00, totalCost: 6.00 },
  { id: "LAND-006", category: "Landscaping", description: "Irrigation system (per lot)", unit: "EA", materialCost: 2000.00, laborCost: 1500.00, totalCost: 3500.00 },

  // ── GENERAL CONDITIONS / OVERHEAD ─────────────────────────
  { id: "GEN-001", category: "General Conditions", description: "Mobilization / demobilization", unit: "LS", materialCost: 0, laborCost: 25000.00, totalCost: 25000.00 },
  { id: "GEN-002", category: "General Conditions", description: "Construction surveying / layout", unit: "LS", materialCost: 0, laborCost: 15000.00, totalCost: 15000.00 },
  { id: "GEN-003", category: "General Conditions", description: "As-built survey and plans", unit: "LS", materialCost: 0, laborCost: 8000.00, totalCost: 8000.00 },
  { id: "GEN-004", category: "General Conditions", description: "Material testing (soils/concrete)", unit: "LS", materialCost: 0, laborCost: 12000.00, totalCost: 12000.00 },
  { id: "GEN-005", category: "General Conditions", description: "Performance bond (2% of contract)", unit: "LS", materialCost: 0, laborCost: 0, totalCost: 0 },
  { id: "GEN-006", category: "General Conditions", description: "Builder's risk insurance", unit: "LS", materialCost: 0, laborCost: 0, totalCost: 0 },
  { id: "GEN-007", category: "General Conditions", description: "Project management / supervision", unit: "MO", materialCost: 0, laborCost: 18000.00, totalCost: 18000.00 },
  { id: "GEN-008", category: "General Conditions", description: "Temporary facilities (trailer, portable)", unit: "MO", materialCost: 2500.00, laborCost: 500.00, totalCost: 3000.00 },
  { id: "GEN-009", category: "General Conditions", description: "Construction entrance maintenance", unit: "MO", materialCost: 500.00, laborCost: 500.00, totalCost: 1000.00 },
  { id: "GEN-010", category: "General Conditions", description: "Utility locate / pothole (per locate)", unit: "EA", materialCost: 0, laborCost: 500.00, totalCost: 500.00 },

  // ── DEMOLITION ────────────────────────────────────────────
  { id: "DEMO-001", category: "Demolition", description: "Pavement removal, asphalt", unit: "SY", materialCost: 0, laborCost: 8.00, totalCost: 8.00 },
  { id: "DEMO-002", category: "Demolition", description: "Pavement removal, concrete", unit: "SY", materialCost: 0, laborCost: 12.00, totalCost: 12.00 },
  { id: "DEMO-003", category: "Demolition", description: "Structure demolition (small)", unit: "LS", materialCost: 0, laborCost: 15000.00, totalCost: 15000.00 },
  { id: "DEMO-004", category: "Demolition", description: "Tree removal, 12\"+ diameter", unit: "EA", materialCost: 0, laborCost: 800.00, totalCost: 800.00 },

  // ── TELECOM / GAS ─────────────────────────────────────────
  { id: "UTIL-001", category: "Utilities", description: "Gas main, 2\" PE", unit: "LF", materialCost: 12.00, laborCost: 18.00, totalCost: 30.00 },
  { id: "UTIL-002", category: "Utilities", description: "Gas service, 1\" PE (to meter)", unit: "EA", materialCost: 400.00, laborCost: 600.00, totalCost: 1000.00 },
  { id: "UTIL-003", category: "Utilities", description: "Telecom conduit, 4\" PVC", unit: "LF", materialCost: 5.00, laborCost: 10.00, totalCost: 15.00 },
  { id: "UTIL-004", category: "Utilities", description: "Telecom handhole", unit: "EA", materialCost: 800.00, laborCost: 600.00, totalCost: 1400.00 },
  { id: "UTIL-005", category: "Utilities", description: "Electric duct bank, 2-way", unit: "LF", materialCost: 15.00, laborCost: 20.00, totalCost: 35.00 },
  { id: "UTIL-006", category: "Utilities", description: "Transformer pad", unit: "EA", materialCost: 1500.00, laborCost: 1000.00, totalCost: 2500.00 },
];

/**
 * Search civil cost items by keyword
 */
export function searchCivilCostItems(keyword: string): CostItem[] {
  const lower = keyword.toLowerCase();
  return civilCostDatabase.filter(
    (item) =>
      item.description.toLowerCase().includes(lower) ||
      item.category.toLowerCase().includes(lower) ||
      item.id.toLowerCase().includes(lower)
  );
}
