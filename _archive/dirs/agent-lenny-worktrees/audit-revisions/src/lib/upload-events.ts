type UploadEvent = {
  id: string;
  fileName: string;
  fileType: string;
  fileSize: number;
  estimateId: string;
  uploadedAt: string;
  ip: string;
};

const MAX_EVENTS = 200;

const events: UploadEvent[] = [];

export function addUploadEvent(event: Omit<UploadEvent, "uploadedAt">) {
  events.unshift({
    ...event,
    uploadedAt: new Date().toISOString(),
  });

  if (events.length > MAX_EVENTS) {
    events.length = MAX_EVENTS;
  }
}

export function getUploadEvents(limit = 50): UploadEvent[] {
  return events.slice(0, Math.max(1, Math.min(limit, MAX_EVENTS)));
}
