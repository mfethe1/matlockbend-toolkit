"use client";

import { useState, useMemo } from "react";
import Link from "next/link";
import { DeleteProjectButton } from "./delete-project-button";
import { ONBOARDING_SAMPLE_DESCRIPTION } from "@/lib/onboarding";

interface DashboardRow {
  id: string;
  project_name: string;
  status: string;
  created_at: string;
  updated_at: string;
  totalBid: number;
  data?: {
    onboardingDescription?: string;
    meta?: { isOnboardingSample?: boolean };
  } | null;
}

/** Truncate bloated AI-generated project names */
function displayName(raw: string | null | undefined): string {
  const name = raw?.trim();
  if (!name) return "Untitled Project";
  if (name.length <= 60) return name;
  const breakMatch = name.slice(0, 60).match(/^(.+?)[.|—\-|]{1}/);
  if (breakMatch && breakMatch[1].length >= 8) return breakMatch[1].trim();
  return name.slice(0, 57) + "…";
}

function formatDate(value: string) {
  return new Date(value).toLocaleDateString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

function formatCurrency(value: number): string {
  if (value === 0) return "—";
  if (value >= 1_000_000) return `$${(value / 1_000_000).toFixed(2)}M`;
  if (value >= 1_000) return `$${(value / 1_000).toFixed(0)}K`;
  return `$${value.toLocaleString()}`;
}

const STATUS_COLORS: Record<string, string> = {
  processing: "bg-yellow-500/10 text-yellow-400 border-yellow-500/20",
  review: "bg-blue-500/10 text-blue-400 border-blue-500/20",
  finalized: "bg-green-500/10 text-green-400 border-green-500/20",
};

type SortField = "name" | "status" | "total" | "created" | "updated";
type SortDir = "asc" | "desc";

export function DashboardClient({ rows }: { rows: DashboardRow[] }) {
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [sortField, setSortField] = useState<SortField>("created");
  const [sortDir, setSortDir] = useState<SortDir>("desc");

  const toggleSort = (field: SortField) => {
    if (sortField === field) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortField(field);
      setSortDir(field === "total" ? "desc" : "asc");
    }
  };

  const sortIndicator = (field: SortField) => {
    if (sortField !== field) return "";
    return sortDir === "asc" ? " ↑" : " ↓";
  };

  const filtered = useMemo(() => {
    let result = rows;

    // Search
    if (search.trim()) {
      const q = search.toLowerCase();
      result = result.filter(
        (r) =>
          (r.project_name ?? "").toLowerCase().includes(q) ||
          r.id.toLowerCase().includes(q)
      );
    }

    // Status filter
    if (statusFilter !== "all") {
      result = result.filter((r) => r.status === statusFilter);
    }

    // Sort
    result = [...result].sort((a, b) => {
      let cmp = 0;
      switch (sortField) {
        case "name":
          cmp = (a.project_name ?? "").localeCompare(b.project_name ?? "");
          break;
        case "status":
          cmp = a.status.localeCompare(b.status);
          break;
        case "total":
          cmp = a.totalBid - b.totalBid;
          break;
        case "created":
          cmp = new Date(a.created_at).getTime() - new Date(b.created_at).getTime();
          break;
        case "updated":
          cmp = new Date(a.updated_at).getTime() - new Date(b.updated_at).getTime();
          break;
      }
      return sortDir === "asc" ? cmp : -cmp;
    });

    return result;
  }, [rows, search, statusFilter, sortField, sortDir]);

  const totalValue = rows.reduce((sum, r) => sum + r.totalBid, 0);

  return (
    <>
      {/* Summary Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
        <div className="rounded-xl border border-gray-800 bg-gray-900/50 p-4">
          <p className="text-xs font-bold text-gray-500 uppercase tracking-wider">Total Projects</p>
          <p className="text-2xl font-bold text-white mt-1">{rows.length}</p>
        </div>
        <div className="rounded-xl border border-gray-800 bg-gray-900/50 p-4">
          <p className="text-xs font-bold text-gray-500 uppercase tracking-wider">Total Pipeline</p>
          <p className="text-2xl font-bold text-blue-400 mt-1">{formatCurrency(totalValue)}</p>
        </div>
        <div className="rounded-xl border border-gray-800 bg-gray-900/50 p-4">
          <p className="text-xs font-bold text-gray-500 uppercase tracking-wider">In Review</p>
          <p className="text-2xl font-bold text-yellow-400 mt-1">{rows.filter((r) => r.status === "review").length}</p>
        </div>
        <div className="rounded-xl border border-gray-800 bg-gray-900/50 p-4">
          <p className="text-xs font-bold text-gray-500 uppercase tracking-wider">Finalized</p>
          <p className="text-2xl font-bold text-green-400 mt-1">{rows.filter((r) => r.status === "finalized").length}</p>
        </div>
      </div>

      {/* Search + Filter Bar */}
      <div className="flex flex-col sm:flex-row gap-3 mb-6">
        <div className="relative flex-1">
          <span className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500">🔍</span>
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search projects..."
            className="w-full pl-10 pr-4 py-2.5 bg-gray-900 border border-gray-800 rounded-lg text-gray-200 text-sm placeholder-gray-600 focus:outline-none focus:border-blue-500/50 focus:ring-1 focus:ring-blue-500/20"
          />
        </div>
        <div className="flex gap-2">
          {["all", "review", "finalized", "processing"].map((s) => (
            <button
              key={s}
              onClick={() => setStatusFilter(s)}
              className={`px-4 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                statusFilter === s
                  ? "bg-blue-600 text-white"
                  : "bg-gray-900 border border-gray-800 text-gray-400 hover:text-white hover:border-gray-700"
              }`}
            >
              {s === "all" ? "All" : s.charAt(0).toUpperCase() + s.slice(1)}
            </button>
          ))}
        </div>
      </div>

      {/* Table */}
      <div className="overflow-x-auto rounded-xl border border-gray-800 bg-gray-900 shadow-2xl">
        <table className="min-w-[760px] w-full text-left border-collapse">
          <thead className="bg-gray-800/50 border-b border-gray-800 text-xs font-bold text-gray-500 uppercase tracking-wider">
            <tr>
              <th className="px-4 py-3 w-[40%] cursor-pointer hover:text-gray-300 select-none" onClick={() => toggleSort("name")}>
                Project{sortIndicator("name")}
              </th>
              <th className="px-4 py-3 w-[12%] text-right cursor-pointer hover:text-gray-300 select-none" onClick={() => toggleSort("total")}>
                Bid Total{sortIndicator("total")}
              </th>
              <th className="px-4 py-3 w-[10%] cursor-pointer hover:text-gray-300 select-none" onClick={() => toggleSort("status")}>
                Status{sortIndicator("status")}
              </th>
              <th className="px-4 py-3 w-[13%] cursor-pointer hover:text-gray-300 select-none" onClick={() => toggleSort("created")}>
                Created{sortIndicator("created")}
              </th>
              <th className="px-4 py-3 w-[13%] cursor-pointer hover:text-gray-300 select-none" onClick={() => toggleSort("updated")}>
                Updated{sortIndicator("updated")}
              </th>
              <th className="px-4 py-3 w-[12%] text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-800/50">
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={6} className="px-4 py-12 text-center text-gray-500">
                  {search ? `No projects matching "${search}"` : "No projects found"}
                </td>
              </tr>
            ) : (
              filtered.map((estimate, index) => {
                const isSample = estimate.data?.meta?.isOnboardingSample === true;
                const statusClass = STATUS_COLORS[estimate.status] ?? STATUS_COLORS.review;

                return (
                  <tr key={estimate.id} className={`${index % 2 === 0 ? "bg-transparent" : "bg-gray-800/20"} hover:bg-gray-800/30 transition-colors group`}>
                    <td className="px-4 py-4">
                      <Link href={`/estimate/${estimate.id}`} className="block group-hover:text-blue-400 transition-colors">
                        <p className="font-semibold text-gray-100 flex items-center gap-2 text-sm">
                          {displayName(estimate.project_name)}
                          {isSample && (
                            <span className="rounded bg-blue-500/10 px-2 py-0.5 text-[10px] font-bold text-blue-400 border border-blue-500/20 uppercase tracking-wider">
                              Sample
                            </span>
                          )}
                        </p>
                      </Link>
                    </td>
                    <td className="px-4 py-4 text-right">
                      <span className={`text-sm font-bold ${estimate.totalBid > 0 ? "text-white" : "text-gray-600"}`}>
                        {estimate.totalBid > 0 ? `$${estimate.totalBid.toLocaleString()}` : "—"}
                      </span>
                    </td>
                    <td className="px-4 py-4">
                      <span className={`inline-flex px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider border ${statusClass}`}>
                        {estimate.status}
                      </span>
                    </td>
                    <td className="px-4 py-4 text-sm text-gray-500">{formatDate(estimate.created_at)}</td>
                    <td className="px-4 py-4 text-sm text-gray-500">{formatDate(estimate.updated_at)}</td>
                    <td className="px-4 py-4">
                      <div className="flex items-center justify-end gap-3">
                        <Link
                          href={`/estimate/${estimate.id}`}
                          className="inline-flex min-h-11 items-center justify-center rounded-md bg-blue-600 px-3 py-1.5 text-xs font-bold text-white hover:bg-blue-500 transition-colors"
                        >
                          View
                        </Link>
                        <DeleteProjectButton estimateId={estimate.id} isSample={isSample} />
                      </div>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </>
  );
}
