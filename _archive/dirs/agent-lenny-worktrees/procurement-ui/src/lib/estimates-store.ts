import type { Estimate } from "@/types/estimate";

// In-memory storage for estimates (shared across API routes)
// TODO: replace with DB persistence in production
export const estimatesStore = new Map<string, Estimate>();
