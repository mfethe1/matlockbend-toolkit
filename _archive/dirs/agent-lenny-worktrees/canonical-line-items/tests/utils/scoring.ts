/**
 * Accuracy scoring engine for BuildBid AI extraction.
 *
 * Compares AI-extracted rooms/counts against ground truth
 * and produces a structured AccuracyReport.
 */

export interface RoomScore {
  name: string;
  expectedArea: number;
  extractedArea: number;
  areaErrorPct: number;
  doorsMatch: boolean;
  windowsMatch: boolean;
  matched: boolean; // was this room found in AI output?
}

export interface AccuracyReport {
  roomsDetected: number;
  roomsExpected: number;
  roomCountMatch: boolean;
  roomScores: RoomScore[];
  totalAreaErrorPct: number;
  doorCountError: number;
  windowCountError: number;
  overallScore: number; // 0-100
}

interface Room {
  name: string;
  area: number;
  perimeter: number;
  doors: number;
  windows: number;
}

interface ExtractionData {
  rooms: Room[];
  totals: {
    totalArea: number;
    garageArea: number;
    totalDoors: number;
    totalWindows: number;
    interiorDoors: number;
    exteriorDoors: number;
  };
}

/**
 * Fuzzy-match room names (case-insensitive, handles common variations).
 */
function matchRoomName(expected: string, extracted: string): boolean {
  const normalize = (s: string) =>
    s.toLowerCase().replace(/[^a-z0-9]/g, "");
  return normalize(expected) === normalize(extracted);
}

/**
 * Find the best matching extracted room for a ground-truth room.
 */
function findMatch(expected: Room, extracted: Room[]): Room | null {
  // Exact name match first
  const nameMatch = extracted.find((r) => matchRoomName(expected.name, r.name));
  if (nameMatch) return nameMatch;

  // Fallback: closest area within 25% that hasn't been matched yet
  const candidates = extracted.filter(
    (r) => Math.abs(r.area - expected.area) / expected.area < 0.25
  );
  if (candidates.length === 1) return candidates[0];

  return null;
}

/**
 * Score an AI extraction against ground truth.
 */
export function scoreExtraction(
  groundTruth: ExtractionData,
  extracted: ExtractionData
): AccuracyReport {
  const roomScores: RoomScore[] = [];
  const usedExtracted = new Set<number>();

  for (const expected of groundTruth.rooms) {
    const match = findMatch(
      expected,
      extracted.rooms.filter((_, i) => !usedExtracted.has(i))
    );

    if (match) {
      const matchIdx = extracted.rooms.indexOf(match);
      usedExtracted.add(matchIdx);

      const areaErrorPct =
        (Math.abs(match.area - expected.area) / expected.area) * 100;

      roomScores.push({
        name: expected.name,
        expectedArea: expected.area,
        extractedArea: match.area,
        areaErrorPct: Math.round(areaErrorPct * 100) / 100,
        doorsMatch: match.doors === expected.doors,
        windowsMatch: match.windows === expected.windows,
        matched: true,
      });
    } else {
      roomScores.push({
        name: expected.name,
        expectedArea: expected.area,
        extractedArea: 0,
        areaErrorPct: 100,
        doorsMatch: false,
        windowsMatch: false,
        matched: false,
      });
    }
  }

  const totalAreaErrorPct =
    (Math.abs(extracted.totals.totalArea - groundTruth.totals.totalArea) /
      groundTruth.totals.totalArea) *
    100;

  const doorCountError =
    extracted.totals.totalDoors - groundTruth.totals.totalDoors;
  const windowCountError =
    extracted.totals.totalWindows - groundTruth.totals.totalWindows;

  // Overall score: weighted composite
  //   40% room detection, 30% area accuracy, 15% doors, 15% windows
  const roomDetectionScore =
    (roomScores.filter((r) => r.matched).length / groundTruth.rooms.length) * 100;

  const avgAreaAccuracy =
    roomScores.length > 0
      ? 100 -
        roomScores.reduce((sum, r) => sum + r.areaErrorPct, 0) /
          roomScores.length
      : 0;

  const doorAccuracy =
    groundTruth.totals.totalDoors > 0
      ? Math.max(
          0,
          100 -
            (Math.abs(doorCountError) / groundTruth.totals.totalDoors) * 100
        )
      : 100;

  const windowAccuracy =
    groundTruth.totals.totalWindows > 0
      ? Math.max(
          0,
          100 -
            (Math.abs(windowCountError) / groundTruth.totals.totalWindows) * 100
        )
      : 100;

  const overallScore =
    Math.round(
      (roomDetectionScore * 0.4 +
        avgAreaAccuracy * 0.3 +
        doorAccuracy * 0.15 +
        windowAccuracy * 0.15) *
        100
    ) / 100;

  return {
    roomsDetected: roomScores.filter((r) => r.matched).length,
    roomsExpected: groundTruth.rooms.length,
    roomCountMatch:
      roomScores.filter((r) => r.matched).length === groundTruth.rooms.length,
    roomScores,
    totalAreaErrorPct: Math.round(totalAreaErrorPct * 100) / 100,
    doorCountError,
    windowCountError,
    overallScore,
  };
}
