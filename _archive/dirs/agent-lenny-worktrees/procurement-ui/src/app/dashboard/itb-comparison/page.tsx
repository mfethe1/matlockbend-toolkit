import { redirect } from "next/navigation";
import { createClient } from "@/utils/supabase/server";
import { adminDb } from "@/lib/db";

type InviteRow = {
  id: string;
  estimate_id: string;
  division_code: string;
  division_name: string;
  trade_label: string;
  subcontractor_name: string | null;
  subcontractor_email: string;
};

type SubmissionRow = {
  invite_id: string;
  bidder_name: string | null;
  bidder_email: string | null;
  quoted_amount: number;
  lead_time_days: number | null;
  submitted_at: string;
};

function fmt(n: number) {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(n);
}

export default async function ITBComparisonPage() {
  const supabase = await createClient();
  const { data: { user } } = await supabase.auth.getUser();
  if (!user) redirect("/login?redirectTo=/dashboard/itb-comparison");

  const invitesRes = await adminDb
    .from("itb_invites")
    .select("id, estimate_id, division_code, division_name, trade_label, subcontractor_name, subcontractor_email")
    .eq("created_by", user.id)
    .order("division_code", { ascending: true }) as { data: InviteRow[] | null; error: unknown };

  const invites = invitesRes.data ?? [];
  const inviteIds = invites.map((i) => i.id);

  const submissionsRes = inviteIds.length
    ? await adminDb
        .from("itb_bid_submissions")
        .select("invite_id, bidder_name, bidder_email, quoted_amount, lead_time_days, submitted_at")
        .in("invite_id", inviteIds)
        .order("quoted_amount", { ascending: true }) as { data: SubmissionRow[] | null; error: unknown }
    : { data: [], error: null };

  const submissionByInvite = new Map((submissionsRes.data ?? []).map((s) => [s.invite_id, s]));
  const rows = invites
    .map((invite) => ({
      invite,
      submission: submissionByInvite.get(invite.id),
    }))
    .filter((row) => row.submission)
    .sort((a, b) => Number(a.submission!.quoted_amount) - Number(b.submission!.quoted_amount));

  return (
    <div className="mx-auto max-w-6xl px-4 py-10">
      <h1 className="text-2xl font-bold text-gray-900">Subcontractor Bid Comparison</h1>
      <p className="text-sm text-gray-600 mt-1">Side-by-side trade-scoped leveling view.</p>

      {(invitesRes.error || submissionsRes.error) ? <p className="mt-4 text-red-600">Failed to load comparison data.</p> : null}

      {rows.length === 0 ? (
        <div className="mt-6 rounded-lg border border-gray-200 bg-white p-6 text-gray-600">No subcontractor bids submitted yet.</div>
      ) : (
        <div className="mt-6 overflow-hidden rounded-xl border border-gray-200 bg-white">
          <table className="w-full text-left text-sm">
            <thead className="bg-gray-50 text-gray-600 border-b border-gray-200">
              <tr>
                <th className="px-3 py-2">Division</th>
                <th className="px-3 py-2">Subcontractor</th>
                <th className="px-3 py-2 text-right">Quote</th>
                <th className="px-3 py-2 text-right">Lead Time</th>
                <th className="px-3 py-2">Submitted</th>
              </tr>
            </thead>
            <tbody>
              {rows.map(({ invite, submission }) => (
                <tr key={invite.id} className="border-b last:border-0">
                  <td className="px-3 py-2">Div {invite.division_code} {invite.division_name}</td>
                  <td className="px-3 py-2">
                    <p className="font-medium text-gray-900">{submission?.bidder_name || invite.subcontractor_name || "Unnamed bidder"}</p>
                    <p className="text-xs text-gray-500">{submission?.bidder_email || invite.subcontractor_email}</p>
                  </td>
                  <td className="px-3 py-2 text-right font-medium">{fmt(Number(submission?.quoted_amount || 0))}</td>
                  <td className="px-3 py-2 text-right">{submission?.lead_time_days ?? "—"} d</td>
                  <td className="px-3 py-2 text-xs text-gray-600">{submission?.submitted_at ? new Date(submission.submitted_at).toLocaleDateString() : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
