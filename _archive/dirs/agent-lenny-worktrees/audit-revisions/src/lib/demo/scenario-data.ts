// src/lib/demo/scenario-data.ts

export interface Conflict {
  id: string;
  type: "spec_mismatch" | "nic_warning" | "scale_hallucination";
  severity: "high" | "medium" | "critical";
  title: string;
  description: string;
  source_a: {
    doc_name: string;
    page: number;
    text: string;
    value: number | string;
    unit?: string;
  };
  source_b: {
    doc_name: string;
    page: number;
    text: string;
    value: number | string;
    unit?: string;
  };
  impact_cost: number;
  status: "open" | "resolved" | "rfi_drafted";
}

export interface LineItem {
  id: string;
  description: string;
  quantity: number;
  unit: string;
  unit_cost: number;
  total_cost: number;
  confidence: number; // 0-100
  requires_initials: boolean;
  status: "pending" | "approved" | "flagged";
}

export const DEMO_SCENARIO = {
  project_name: "Eckert Dummy Project - Monday Demo",
  conflicts: [
    {
      id: "conflict-001",
      type: "spec_mismatch",
      severity: "critical",
      title: "Concrete PSI Specification Mismatch",
      description: "Blueprint calls for standard 3000 PSI mix, but Project Manual (Spec Book) explicitly requires 4000 PSI with fiber mesh for all exterior flatwork.",
      source_a: {
        doc_name: "C-4.1 Site Plan",
        page: 4,
        text: "4\" Conc. Walk (3000 PSI)",
        value: 3000,
        unit: "PSI"
      },
      source_b: {
        doc_name: "Project Manual Vol. 1",
        page: 312,
        text: "Section 033000: All exterior flatwork shall be 4000 PSI compressive strength with synthetic fiber reinforcement.",
        value: 4000,
        unit: "PSI"
      },
      impact_cost: 12500.00, // Cost difference
      status: "open"
    }
  ] as Conflict[],
  line_items: [
    {
      id: "item-101",
      description: "Exterior Concrete Sidewalk (4\" Depth)",
      quantity: 14500,
      unit: "SF",
      unit_cost: 8.50,
      total_cost: 123250.00,
      confidence: 98,
      requires_initials: true, // Cognitive Friction Trigger
      status: "pending"
    },
    {
      id: "item-102",
      description: "Curb & Gutter (Type 2)",
      quantity: 2200,
      unit: "LF",
      unit_cost: 32.00,
      total_cost: 70400.00,
      confidence: 82, // Low confidence trigger
      requires_initials: true,
      status: "pending"
    }
  ] as LineItem[]
};
