import { NextResponse } from "next/server";
import { adminDb } from "@/lib/db";

export async function GET() {
  return POST();
}

export async function POST() {
  try {
    // Verify Supabase tables are accessible (migrations already applied via supabase db push)
    const { error } = await adminDb.from("profiles").select("id").limit(1);
    if (error) {
      console.error("[Init] Supabase check failed:", error.message);
      return NextResponse.json(
        { error: "Failed to initialize database", detail: error.message },
        { status: 500 }
      );
    }
    return NextResponse.json({ status: "ok", message: "Database ready (Supabase)" });
  } catch (error) {
    console.error("DB init error:", error);
    return NextResponse.json(
      { error: "Failed to initialize database" },
      { status: 500 }
    );
  }
}
