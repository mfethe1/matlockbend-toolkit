import type {
  Estimate,
  ProcurementClass,
  ProcurementScheduleAnalysis,
  ScheduleCriticality,
} from "@/types/estimate";

export const PROCUREMENT_SCHEDULE_ANALYZED_SUBJECT =
  "buildbid.procurement.schedule-impact.analyzed.v1";

export interface ProcurementEventPublisher {
  publish<TPayload>(subject: string, payload: TPayload): Promise<void> | void;
}

export type ProcurementScheduleAnalyzedEvent = {
  schemaVersion: "1.0";
  eventType: "procurement.schedule_impact.analyzed";
  estimateId: string;
  projectName: string;
  generatedAt: string;
  referenceDate: string;
  projectTimeline: {
    startDate: string;
    endDate: string;
    durationDays: number;
  };
  longLeadCount: number;
  analyzedCount: number;
  criticalCount: number;
  highCount: number;
  items: Array<{
    lineItemId: string;
    description: string;
    procurementClass: ProcurementClass;
    scheduleCriticality: ScheduleCriticality;
    floatDays: number;
    approvalDeadline: string;
    mustReleaseBy: string;
    neededOnSiteBy: string;
  }>;
};

export function createProcurementScheduleAnalyzedEvent(
  estimate: Pick<Estimate, "id" | "projectName">,
  analysis: ProcurementScheduleAnalysis
): ProcurementScheduleAnalyzedEvent {
  const longLead = analysis.longLeadItems;

  return {
    schemaVersion: "1.0",
    eventType: "procurement.schedule_impact.analyzed",
    estimateId: estimate.id,
    projectName: estimate.projectName,
    generatedAt: analysis.generatedAt,
    referenceDate: analysis.referenceDate,
    projectTimeline: {
      startDate: analysis.projectTimeline.startDate,
      endDate: analysis.projectTimeline.endDate,
      durationDays: analysis.projectTimeline.durationDays,
    },
    longLeadCount: longLead.length,
    analyzedCount: analysis.analyzedItems.length,
    criticalCount: longLead.filter((item) => item.scheduleCriticality === "critical").length,
    highCount: longLead.filter((item) => item.scheduleCriticality === "high").length,
    items: longLead.map((item) => ({
      lineItemId: item.lineItemId,
      description: item.description,
      procurementClass: item.procurementClass,
      scheduleCriticality: item.scheduleCriticality,
      floatDays: item.floatDays,
      approvalDeadline: item.approvalDeadline,
      mustReleaseBy: item.mustReleaseBy,
      neededOnSiteBy: item.neededOnSiteBy,
    })),
  };
}

export async function publishProcurementScheduleAnalyzedEvent(args: {
  estimate: Pick<Estimate, "id" | "projectName">;
  analysis: ProcurementScheduleAnalysis;
  publisher?: ProcurementEventPublisher;
  subject?: string;
}): Promise<{
  published: boolean;
  subject: string;
  payload: ProcurementScheduleAnalyzedEvent;
  reason?: string;
}> {
  const subject = args.subject || PROCUREMENT_SCHEDULE_ANALYZED_SUBJECT;
  const payload = createProcurementScheduleAnalyzedEvent(args.estimate, args.analysis);

  if (!args.publisher) {
    return {
      published: false,
      subject,
      payload,
      reason: "NO_PUBLISHER_CONFIGURED",
    };
  }

  try {
    await args.publisher.publish(subject, payload);
    return {
      published: true,
      subject,
      payload,
    };
  } catch (error) {
    return {
      published: false,
      subject,
      payload,
      reason: error instanceof Error ? error.message : "PUBLISH_FAILED",
    };
  }
}
