import { NextResponse } from "next/server";
import { getUploadEvents } from "@/lib/upload-events";
import { createClient } from "@/utils/supabase/server";

function parseCsvSet(value?: string): Set<string> {
  return new Set(
    (value ?? "")
      .split(",")
      .map((item) => item.trim().toLowerCase())
      .filter(Boolean),
  );
}

function getAdminEmails(): Set<string> {
  return parseCsvSet([process.env.ADMIN_EMAILS, process.env.UPLOAD_METRICS_ADMIN_EMAILS].filter(Boolean).join(","));
}

function getAdminUserIds(): Set<string> {
  return parseCsvSet([process.env.ADMIN_USER_IDS, process.env.UPLOAD_METRICS_ADMIN_USER_IDS].filter(Boolean).join(","));
}

function isAllowedAdmin(user: { id?: string | null; email?: string | null }): boolean {
  const adminsByEmail = getAdminEmails();
  const adminsById = getAdminUserIds();

  if (adminsByEmail.size === 0 && adminsById.size === 0) return false;

  const userId = user.id?.toLowerCase();
  const userEmail = user.email?.toLowerCase();

  if (userId && adminsById.has(userId)) return true;
  if (userEmail && adminsByEmail.has(userEmail)) return true;

  return false;
}

export async function GET() {
  const supabase = await createClient();
  const {
    data: { user },
    error: authError,
  } = await supabase.auth.getUser();

  if (authError || !user) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  if (!isAllowedAdmin({ id: user.id, email: user.email })) {
    return NextResponse.json({ error: "Forbidden" }, { status: 403 });
  }

  const recentUploads = getUploadEvents(50).map((event) => ({
    id: event.id,
    fileName: event.fileName,
    fileType: event.fileType,
    fileSize: event.fileSize,
    estimateId: event.estimateId,
    uploadedAt: event.uploadedAt,
  }));

  return NextResponse.json({
    total: recentUploads.length,
    uploads: recentUploads,
    activeUploadUrl: "https://buildbid.app/upload",
  });
}
