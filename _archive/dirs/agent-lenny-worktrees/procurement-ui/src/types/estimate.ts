export interface LineItemValidationIssue {
  code: string;
  severity: "error" | "warning" | "info";
  message: string;
  suggestion: string;
  engineeringNote?: string;
}

export interface LineItem {
  id: string;
  category: string; // e.g. "Framing", "Electrical", "Plumbing"
  description: string;
  quantity: number;
  unit: string; // e.g. "sqft", "lf", "ea"
  unitCost: number;
  totalCost: number;
  baseUnitCost?: number; // original cost before markup distribution
  baseTotalCost?: number; // original total before markup distribution
  confidence: number; // 0-1, AI confidence score
  source: "ai" | "manual" | "adjusted" | "cost-db" | "blended" | "ai-estimate" | "planswift-import" | "bluebeam-import" | "quickbooks-import";
  needsReview?: boolean;
  reviewReason?: string;
  requiresVerification?: boolean;
  verificationHint?: string;
  syntheticAudit?: boolean;
  notes?: string;
  costCode?: string;
  nicExcluded?: boolean;
  /** Contextual validation results from the line-item validator */
  validationIssues?: LineItemValidationIssue[];
  /** Overall validation status: error = should not be in this estimate */
  validationStatus?: "pass" | "warning" | "error";
  /** Actual tracking */
  actualCost?: number;
  actualQuantity?: number;
}

export interface NICExclusion {
  item: string;
  note: string;
  page?: string;
  costImpact?: number;
}

export interface Room {
  id: string;
  name: string;
  area: number; // sqft
  perimeter: number; // lf
  doors: number;
  windows: number;
}

export interface Lot {
  id: string;
  name: string;
  area: number; // sqft
  lotType: "residential" | "commercial" | "open_space" | "utility" | "road_row";
  polygon?: [number, number][]; // normalized coordinates
  notes?: string;
}

export interface Estimate {
  id: string;
  projectName: string;
  createdAt: string;
  updatedAt?: string;
  /** Monotonic revision token for optimistic concurrency on estimate mutation saves. */
  revision?: number;
  status: "processing" | "review" | "finalized";
  changeOrders?: any[];
  rooms: Room[];
  lots?: Lot[];
  totalLotCount?: number;
  lineItems: LineItem[];
  subtotal: number;
  markup: number; // percentage (Overhead + Profit)
  profit?: number; // extra profit margin percentage
  markupDistributed?: boolean; // whether markup is bundled into line items
  markupConfig?: {
    overhead: number;
    profit: number;
    bond_insurance: number;
    contingency: number;
    mobilization: number;
    distributeEvenly: boolean;
  };
  total: number;
  totalCost?: number; // Alias for total (used by some routes)
  confidence: number; // 0-1, overall estimate confidence
  lowRange: number; // Estimated low end of the price range
  highRange: number; // Estimated high end of the price range
  blueprintUrl: string;
  nicExclusions?: NICExclusion[];
  conflictCount?: number;
  actualTotal?: number;
  scheduleStartDate?: string;
  scheduleEndDate?: string;
  actualStartDate?: string;
  actualEndDate?: string;
}
