"use client";

import { useEffect, useState, useCallback } from "react";
import { useParams } from "next/navigation";
import type { Estimate, LineItem } from "@/types/estimate";
import { EditableLineItem } from "@/components/editable-line-item";
import { AgentPanel } from "@/components/agent-panel";
import { ValidationDashboard } from "@/components/validation-dashboard";
import { FloorPlan3DViewer, generateSampleHouse } from "@/components/three-d-viewer";
import { LotGrid, LotDrilldownPanel, buildLotsFromEstimate, type LotData, type HouseEnvelope } from "@/components/lot-drilldown";
import { Site3DViewer } from "@/components/site-3d-viewer";
import Link from "next/link";
import { SendToQuickBooks } from "@/components/send-to-quickbooks";
import { FinancialAudit } from "@/components/financial-audit";
import { ScheduleAudit } from "@/components/schedule-audit";
import { ChangeOrdersPanel } from "@/components/change-orders-panel";

interface EditHistory {
  timestamp: Date;
  itemId: string;
  field: string;
  oldValue: string | number;
  newValue: string | number;
}

interface ReviewCouncilFinding {
  source: "rules" | "proactive" | "ai" | "historical";
  severity: "critical" | "warning" | "info";
  code: string;
  message: string;
}

interface ReviewCouncilReport {
  createdAt: string;
  readinessScore: number;
  recommendation: "APPROVE" | "REVISE" | "REJECT";
  findings: ReviewCouncilFinding[];
  actionItems: string[];
}

interface EstimateApproval {
  approved_by: string | null;
  approved_at: string | null;
  reason: string | null;
}

interface EstimateChangeEvent {
  id: string | number;
  event_type: string;
  created_at: string;
}

function truncateProjectNameShort(name?: string, maxLength = 80): string {
  const value = (name || "Untitled Project").trim();
  if (value.length <= maxLength) return value;
  return `${value.slice(0, Math.max(0, maxLength - 3)).trim()}...`;
}

export default function EstimatePage() {
  const params = useParams();
  const id = params.id as string;
  const [estimate, setEstimate] = useState<Estimate | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [approved, setApproved] = useState<Record<string, string>>({});
  const [manualValues, setManualValues] = useState<Record<string, string>>({});
  const [viewStartAt] = useState<number>(Date.now());
  const [securityModal, setSecurityModal] = useState<string | null>(null);
  const [lockedItems, setLockedItems] = useState<Record<string, boolean>>({});
  const [chatOpen, setChatOpen] = useState(false);
  const [editHistory, setEditHistory] = useState<EditHistory[]>([]);
  const [showDashboard, setShowDashboard] = useState(true);
  const [viewMode, setViewMode] = useState<"2d" | "3d" | "lots" | "outcomes" | "subcontractors" | "schedule" | "financials" | "change-orders">("2d");
  const [isContractorMode, setIsContractorMode] = useState(true);
  const [lots, setLots] = useState<LotData[]>([]);
  const [selectedLotId, setSelectedLotId] = useState<string | null>(null);
  const [lotsInitialized, setLotsInitialized] = useState(false);
  const [councilReport, setCouncilReport] = useState<ReviewCouncilReport | null>(null);
  const [councilOpen, setCouncilOpen] = useState(false);
  const [projectNameEditing, setProjectNameEditing] = useState(false);
  const [projectNameDraft, setProjectNameDraft] = useState("");
  const [collapsedCategories, setCollapsedCategories] = useState<Record<string, boolean>>({});
  const [tradeFilter, setTradeFilter] = useState<string>("All");


  // ... (inside EstimatePage component)

  const handleUpdateMarkup = useCallback((newMarkup: number) => {
    setEstimate((prev) => {
      if (!prev) return prev;
      const subtotal = prev.lineItems.reduce((s, i) => s + (i.baseTotalCost || i.totalCost), 0);
      const profitAmount = subtotal * ((prev.profit || 0) / 100);
      const markupAmount = subtotal * (newMarkup / 100);
      return {
        ...prev,
        markup: newMarkup,
        total: Math.round((subtotal + markupAmount + profitAmount) * 100) / 100,
      };
    });
  }, []);

  const handleUpdateProfit = useCallback((newProfit: number) => {
    setEstimate((prev) => {
      if (!prev) return prev;
      const subtotal = prev.lineItems.reduce((s, i) => s + (i.baseTotalCost || i.totalCost), 0);
      const markupAmount = subtotal * (prev.markup / 100);
      const profitAmount = subtotal * (newProfit / 100);
      return {
        ...prev,
        profit: newProfit,
        total: Math.round((subtotal + markupAmount + profitAmount) * 100) / 100,
      };
    });
  }, []);

  const handleDistributeMarkup = useCallback(() => {
    setEstimate((prev) => {
      if (!prev || prev.markupDistributed) return prev;
      
      const totalFactor = 1 + ((prev.markup + (prev.profit || 0)) / 100);
      const newItems = prev.lineItems.map(item => ({
        ...item,
        baseUnitCost: item.unitCost,
        baseTotalCost: item.totalCost,
        unitCost: Math.round(item.unitCost * totalFactor * 100) / 100,
        totalCost: Math.round(item.totalCost * totalFactor * 100) / 100,
      }));

      return {
        ...prev,
        lineItems: newItems,
        markupDistributed: true,
      };
    });
  }, []);

  const handleUndistributeMarkup = useCallback(() => {
    setEstimate((prev) => {
      if (!prev || !prev.markupDistributed) return prev;
      
      const newItems = prev.lineItems.map(item => ({
        ...item,
        unitCost: item.baseUnitCost ?? item.unitCost,
        totalCost: item.baseTotalCost ?? item.totalCost,
      }));

      const subtotal = newItems.reduce((s, i) => s + i.totalCost, 0);
      // We'll need to remember what the markup was, or default to 20
      const restoredMarkup = 20; 
      const markupAmount = subtotal * (restoredMarkup / 100);

      return {
        ...prev,
        lineItems: newItems,
        markup: restoredMarkup,
        markupDistributed: false,
        subtotal: Math.round(subtotal * 100) / 100,
        total: Math.round((subtotal + markupAmount) * 100) / 100,
      };
    });
  }, []);
  const [selectedItemId, setSelectedItemId] = useState<string | null>(null);
  const [newItemForm, setNewItemForm] = useState({
    category: "General",
    description: "",
    quantity: "",
    unit: "EA",
    unitCost: "",
  });
  const [saving, setSaving] = useState(false);
  const [outcomeOpen, setOutcomeOpen] = useState(false);
  const [outcomeSaving, setOutcomeSaving] = useState(false);
  const [approval, setApproval] = useState<EstimateApproval | null>(null);
  const [changeEvents, setChangeEvents] = useState<EstimateChangeEvent[]>([]);
  const [approving, setApproving] = useState(false);
  const [outcomeForm, setOutcomeForm] = useState({
    outcome: "pending" as "won" | "lost" | "no_bid" | "pending",
    awardedPrice: "",
    notes: "",
  });

  const handleSave = async () => {
    if (!estimate) return;
    setSaving(true);
    try {
      const response = await fetch(`/api/estimate/${id}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ estimate }),
      });
      if (!response.ok) throw new Error("Failed to save estimate");
      alert("Estimate saved successfully!");
    } catch (err) {
      alert(err instanceof Error ? err.message : "Save failed");
    } finally {
      setSaving(false);
    }
  };

  const loadGovernance = useCallback(async () => {
    try {
      const response = await fetch(`/api/estimate/${id}/approval`);
      if (!response.ok) return;
      const json = await response.json();
      setApproval(json.approval || null);
      setChangeEvents(Array.isArray(json.changeEvents) ? json.changeEvents : []);
    } catch {
      // no-op
    }
  }, [id]);

  const flaggedCount = estimate?.lineItems.filter((item) => item.needsReview || item.validationStatus === "error").length ?? 0;

  const handleApproveEstimate = useCallback(async () => {
    setApproving(true);
    try {
      const reason = `Verified ${Object.values(approved).filter(Boolean).length}/${flaggedCount || 0} flagged items`;
      const response = await fetch(`/api/estimate/${id}/approval`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reason }),
      });

      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(body.error || "Approval failed");
      }

      await loadGovernance();
      alert("Estimate approval persisted.");
    } catch (err) {
      alert(err instanceof Error ? err.message : "Approval failed");
    } finally {
      setApproving(false);
    }
  }, [approved, flaggedCount, id, loadGovernance]);

  const handleRecordOutcome = async () => {
    if (!estimate) return;

    setOutcomeSaving(true);
    try {
      const response = await fetch("/api/bid-outcome", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          estimateId: estimate.id,
          outcome: outcomeForm.outcome,
          awardedPrice: outcomeForm.awardedPrice ? Number(outcomeForm.awardedPrice) : undefined,
          notes: outcomeForm.notes.trim() || undefined,
        }),
      });

      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(body.error || "Failed to record outcome");
      }

      setOutcomeOpen(false);
      setOutcomeForm({ outcome: "pending", awardedPrice: "", notes: "" });
      alert("Bid outcome recorded.");
    } catch (err) {
      alert(err instanceof Error ? err.message : "Failed to record outcome");
    } finally {
      setOutcomeSaving(false);
    }
  };

  useEffect(() => {
    async function loadEstimate() {
      try {
        const response = await fetch(`/api/estimate/${id}`);
        if (!response.ok) {
          throw new Error("Estimate not found");
        }
        const json = await response.json();
        
        let est: Estimate;
        if (json.estimate) {
          const raw = json.estimate;
          const data = raw.data || raw;
          setCouncilReport((data.reviewCouncilLatest as ReviewCouncilReport) || null);
          est = {
            id: raw.id,
            projectName: truncateProjectNameShort(raw.project_name || data.projectName || "Untitled Project"),
            createdAt: raw.created_at || data.createdAt || new Date().toISOString(),
            updatedAt: raw.updated_at || data.updatedAt,
            revision: typeof raw.revision === "number" ? raw.revision : data.revision,
            status: raw.status || data.status || "review",
            changeOrders: Array.isArray(data.changeOrders) ? data.changeOrders : [],
            rooms: data.rooms || [],
            lineItems: (data.lineItems || []).map((li: Partial<LineItem>, idx: number) => ({
              ...(li as LineItem),
              id: li.id || `li-${idx}`,
              category: li.category || "Uncategorized",
              description: li.description || "",
              quantity: li.quantity || 0,
              unit: li.unit || "EA",
              unitCost: li.unitCost || 0,
              totalCost: li.totalCost || 0,
              confidence: li.confidence ?? 0.85,
              source: li.source || "ai",
            })),
            subtotal: data.subtotal || data.totalCost || 0,
            markup: data.markup ?? 20,
            profit: data.profit,
            markupDistributed: data.markupDistributed,
            markupConfig: data.markupConfig,
            total: data.total || data.totalCost || 0,
            totalCost: data.totalCost,
            lots: data.lots,
            totalLotCount: data.totalLotCount,
            confidence: data.confidence ?? 0.85,
            lowRange: data.lowRange || 0,
            highRange: data.highRange || 0,
            blueprintUrl: data.blueprintUrl || "",
            nicExclusions: data.nicExclusions,
            conflictCount: data.conflictCount,
            actualTotal: data.actualTotal,
            scheduleStartDate: data.scheduleStartDate,
            scheduleEndDate: data.scheduleEndDate,
            actualStartDate: data.actualStartDate,
            actualEndDate: data.actualEndDate,
            procurementScheduleAnalysis: data.procurementScheduleAnalysis,
          };
        } else {
          est = json;
          setCouncilReport(((json as any).reviewCouncilLatest as ReviewCouncilReport) || null);
          est.lineItems = (est.lineItems || []).map((li, idx) => ({
            ...li,
            id: li.id || `li-${idx}`,
            source: li.source || "ai",
            confidence: li.confidence ?? 0.85,
          }));
        }
        
        setEstimate(est);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load estimate");
      } finally {
        setLoading(false);
      }
    }

    loadEstimate();
  }, [id]);

  useEffect(() => {
    void loadGovernance();
  }, [loadGovernance]);

  useEffect(() => {
    if (estimate?.projectName) setProjectNameDraft(estimate.projectName);
  }, [estimate?.projectName]);

  // Initialize lots from estimate data when it loads
  useEffect(() => {
    if (estimate && !lotsInitialized) {
      if (estimate.lots && estimate.lots.length > 0) {
        // Use extracted lots directly
        const builtLots = estimate.lots.map(lot => ({
          id: lot.id,
          name: lot.name,
          area: lot.area,
          polygon: lot.polygon,
          envelope: (lot.lotType === "open_space" || lot.lotType === "utility" || lot.lotType === "road_row") 
            ? "vacant" as const 
            : "ranch" as const,
          assignedItems: [] as string[],
        }));
        setLots(builtLots);
      } else if (estimate.rooms.length > 0) {
        // Fallback: build lots from rooms
        const builtLots = buildLotsFromEstimate(estimate.rooms);
        setLots(builtLots);
      }
      setLotsInitialized(true);
    }
  }, [estimate, lotsInitialized]);

  // Lot envelope change handler
  const handleEnvelopeChange = useCallback((lotId: string, envelope: HouseEnvelope) => {
    setLots(prev => prev.map(lot =>
      lot.id === lotId ? { ...lot, envelope } : lot
    ));
  }, []);

  // ─── Mutations ───
  const handleUpdateItem = useCallback((itemId: string, updates: Partial<LineItem>) => {
    if (!estimate) return;
    const item = estimate.lineItems.find((i) => i.id === itemId);
    if (!item) return;

    const historyEntries: EditHistory[] = [];
    for (const [key, newVal] of Object.entries(updates)) {
      const oldVal = (item as unknown as Record<string, unknown>)[key];
      if (oldVal !== newVal) {
        historyEntries.push({ timestamp: new Date(), itemId, field: key, oldValue: oldVal as string | number, newValue: newVal as string | number });
      }
    }
    setEditHistory((prev) => [...prev, ...historyEntries]);

    setEstimate((prev) => {
      if (!prev) return prev;
      const newItems = prev.lineItems.map((i) => i.id === itemId ? { ...i, ...updates } : i);
      const subtotal = newItems.reduce((s, i) => s + i.totalCost, 0);
      const markupAmount = subtotal * (prev.markup / 100);
      return {
        ...prev,
        lineItems: newItems,
        subtotal: Math.round(subtotal * 100) / 100,
        total: Math.round((subtotal + markupAmount) * 100) / 100,
      };
    });
  }, [estimate]);

  const handleAddItem = useCallback((newItem: Omit<LineItem, "id">) => {
    const generatedId = `manual-${Date.now()}`;
    setEstimate((prev) => {
      if (!prev) return prev;
      const item: LineItem = {
        ...newItem,
        id: generatedId,
        source: "manual",
        confidence: Math.min(newItem.confidence ?? 0.85, 1),
        needsReview: true,
        reviewReason: "Manually added by user — verify once before export.",
      };
      const newItems = [...prev.lineItems, item];
      const subtotal = newItems.reduce((s, i) => s + i.totalCost, 0);
      const markupAmount = subtotal * (prev.markup / 100);
      return {
        ...prev,
        lineItems: newItems,
        subtotal: Math.round(subtotal * 100) / 100,
        total: Math.round((subtotal + markupAmount) * 100) / 100,
      };
    });
    setSelectedItemId(generatedId);
  }, []);

  const handleAddManualItem = useCallback(() => {
    const parsedQuantity = Number(newItemForm.quantity);
    const parsedUnitCost = Number(newItemForm.unitCost);

    if (!newItemForm.description.trim() || !parsedQuantity || Number.isNaN(parsedQuantity) || parsedQuantity < 0) return;
    if (Number.isNaN(parsedUnitCost) || parsedUnitCost < 0) return;

    handleAddItem({
      category: newItemForm.category || "General",
      description: newItemForm.description.trim(),
      quantity: parsedQuantity,
      unit: newItemForm.unit || "EA",
      unitCost: parsedUnitCost,
      totalCost: Math.round(parsedQuantity * parsedUnitCost * 100) / 100,
      source: "manual",
      confidence: 0.85,
      needsReview: true,
      reviewReason: "Manually added by user — verify quantity and scope.",
    });

    setNewItemForm({
      category: newItemForm.category || "General",
      description: "",
      quantity: "",
      unit: newItemForm.unit || "EA",
      unitCost: "",
    });
  }, [handleAddItem, newItemForm]);

  const handleRemoveItem = useCallback((itemId: string) => {
    setEstimate((prev) => {
      if (!prev) return prev;
      const newItems = prev.lineItems.filter((i) => i.id !== itemId);
      const subtotal = newItems.reduce((s, i) => s + i.totalCost, 0);
      const markupAmount = subtotal * (prev.markup / 100);
      return {
        ...prev,
        lineItems: newItems,
        subtotal: Math.round(subtotal * 100) / 100,
        total: Math.round((subtotal + markupAmount) * 100) / 100,
      };
    });
    setSelectedItemId((prev) => (prev === itemId ? null : prev));
  }, []);

  const handleUndo = useCallback(() => {
    if (editHistory.length === 0) return;
    const lastEdit = editHistory[editHistory.length - 1];
    setEditHistory((prev) => prev.slice(0, -1));

    setEstimate((prev) => {
      if (!prev) return prev;
      const newItems = prev.lineItems.map((i) =>
        i.id === lastEdit.itemId ? { ...i, [lastEdit.field]: lastEdit.oldValue } : i
      );
      const recalced = newItems.map((i) => {
        if (i.id === lastEdit.itemId && (lastEdit.field === "quantity" || lastEdit.field === "unitCost")) {
          return { ...i, totalCost: Math.round(i.quantity * i.unitCost * 100) / 100 };
        }
        return i;
      });
      const subtotal = recalced.reduce((s, i) => s + i.totalCost, 0);
      const markupAmount = subtotal * (prev.markup / 100);
      return {
        ...prev,
        lineItems: recalced,
        subtotal: Math.round(subtotal * 100) / 100,
        total: Math.round((subtotal + markupAmount) * 100) / 100,
      };
    });
  }, [editHistory]);

  const handleApprove = useCallback((item: LineItem) => {
    const elapsedMs = Date.now() - viewStartAt;
    if (item.totalCost >= 50000 && elapsedMs < 3000) {
      setSecurityModal("Security Audit: Please manually verify the linear footage on plan sheet C-4 before proceeding.");
      return;
    }
    if ((item.syntheticAudit || item.confidence < 0.9) && !manualValues[item.id]?.trim()) {
      setSecurityModal("Manual verification required: enter verified value/notes before approval.");
      return;
    }
    
    // Check if user is already saved, if not ask
    let userName = localStorage.getItem("bidcraft_user_name") || "Current User";
    if (userName === "Current User") {
      const promptedName = window.prompt("Enter your name for verification (e.g. Michael, Estimator):");
      if (promptedName?.trim()) {
        userName = promptedName.trim();
        localStorage.setItem("bidcraft_user_name", userName);
      }
    }
    setApproved((prev) => ({ ...prev, [item.id]: userName }));
  }, [viewStartAt, manualValues]);

  const isCriticalZeroItem = (item: LineItem): boolean => {
    const isFreeByDesign =
      !!(item.reviewReason && /nic|by others|excluded|future phase/i.test(item.reviewReason));
    if (isFreeByDesign) return false;

    return (
      Number(item.totalCost) <= 0 ||
      Number(item.unitCost) <= 0 ||
      Number(item.quantity) <= 0
    );
  };

  const selectedItem = selectedItemId
    ? estimate?.lineItems.find((i) => i.id === selectedItemId) || null
    : null;

  const flaggedItems = estimate
    ? estimate.lineItems.filter((i) => i.confidence < 0.9 || i.needsReview || i.syntheticAudit || isCriticalZeroItem(i))
    : [];
  const blockingZeroItems = estimate
    ? estimate.lineItems.filter((i) => isCriticalZeroItem(i) && !approved[i.id])
    : [];


  const handleExportCSV = useCallback(() => {
    if (!estimate) return;
    const headers = ["Category", "Description", "Quantity", "Unit", "Unit Cost", "Total Cost", "Confidence"];
    const rows = estimate.lineItems.map(item => [
      `"${item.category}"`,
      `"${item.description.replace(/"/g, '""')}"`,
      item.quantity,
      `"${item.unit}"`,
      item.unitCost,
      item.totalCost,
      item.confidence
    ]);
    const csvContent = [headers.join(","), ...rows.map(r => r.join(","))].join("\n");
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `Estimate_${estimate.projectName.replace(/\s+/g, '_')}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  }, [estimate]);

  const handleEmailDraft = useCallback((provider: 'gmail' | 'outlook' | 'default') => {
    if (!estimate) return;
    const subject = encodeURIComponent(`Estimate for ${estimate.projectName}`);
    const bodyText = `Hi there,\n\nI've prepared the estimate for ${estimate.projectName}.\n\nTotal Bid: $${estimate.total.toLocaleString()}\n\nLet me know if you have any questions.\n\nThank you!`;
    const body = encodeURIComponent(bodyText);
    
    if (provider === 'gmail') {
      window.open(`https://mail.google.com/mail/?view=cm&fs=1&su=${subject}&body=${body}`, '_blank');
    } else if (provider === 'outlook') {
      window.open(`https://outlook.office.com/mail/deeplink/compose?subject=${subject}&body=${body}`, '_blank');
    } else {
      window.location.href = `mailto:?subject=${subject}&body=${body}`;
    }
  }, [estimate]);

  const handleExportPDF = useCallback(() => {
    if (!estimate) return;
    window.open(`/api/estimate/${estimate.id}/proposal?format=pdf`, '_blank');
  }, [estimate]);

  if (loading) return (
    <div className="min-h-screen bg-slate-950 flex items-center justify-center">
      <div className="text-center">
        <div className="inline-block h-12 w-12 animate-spin rounded-full border-4 border-solid border-blue-600 border-r-transparent" />
        <p className="mt-4 text-slate-400">Restoring estimate...</p>
      </div>
    </div>
  );

  if (error || !estimate) return (
    <div className="min-h-screen bg-slate-950 flex items-center justify-center text-slate-400">
      <div className="text-center">
        <p className="text-red-500 text-lg">{error || "Estimate not found"}</p>
        <Link href="/" className="mt-4 inline-block text-blue-500 hover:underline">Return to home</Link>
      </div>
    </div>
  );

  const groupedItems = estimate.lineItems.reduce((acc, item) => {
    if (tradeFilter !== "All" && item.category !== tradeFilter) return acc;
    if (!acc[item.category]) acc[item.category] = [];
    acc[item.category].push(item);
    return acc;
  }, {} as Record<string, LineItem[]>);

  const totalSF = estimate.rooms.reduce((sum, room) => sum + room.area, 0);
  const canExport = flaggedItems.every((i) => approved[i.id]);
  const approvalReady = canExport && !!approval?.approved_at;
  const exportReadinessPct = Math.round((Object.values(approved).filter(Boolean).length / (flaggedItems.length || 1)) * 100);
  const displayProjectName = truncateProjectNameShort(estimate.projectName, 80);

  const uploadedFileNames = (() => {
    const data = estimate as unknown as Record<string, unknown>;
    const dataRecord = (data?.data as Record<string, unknown> | undefined) ?? undefined;
    const candidates = [
      dataRecord?.uploadedFileNames,
      dataRecord?.files,
      dataRecord?.fileNames,
      dataRecord?.uploads,
      data?.uploadedFileNames,
    ];

    for (const candidate of candidates) {
      if (Array.isArray(candidate)) {
        const names = candidate
          .map((entry) => {
            if (typeof entry === "string") return entry;
            if (entry && typeof entry === "object" && "fileName" in entry) {
              return String((entry as { fileName?: unknown }).fileName ?? "");
            }
            return "";
          })
          .map((name) => name.trim())
          .filter(Boolean);
        if (names.length) return names;
      }
    }

    if (estimate.blueprintUrl) {
      const fileName = estimate.blueprintUrl.split("/").pop();
      return fileName ? [decodeURIComponent(fileName)] : [];
    }

    return [];
  })();

  async function handleRenameProject() {
    if (!estimate) return;
    const nextName = projectNameDraft.trim();
    if (!nextName || nextName === estimate.projectName) {
      setProjectNameEditing(false);
      return;
    }

    try {
      const updatedEstimate = { ...estimate, projectName: nextName };
      const response = await fetch(`/api/estimate/${id}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ estimate: updatedEstimate }),
      });
      if (!response.ok) throw new Error("Failed to rename project");
      setEstimate(updatedEstimate);
      setProjectNameEditing(false);
    } catch (err) {
      alert(err instanceof Error ? err.message : "Rename failed");
    }
  }




  const estimatedBlockingZeroCount = blockingZeroItems.length;

  return (
    <div className="min-h-screen bg-slate-950 text-slate-50 py-8">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        
        {/* Header */}
        <div className="mb-8 flex flex-col gap-6">
          <div>
            <div className="mb-3 text-sm text-slate-400">
              <Link href="/dashboard" className="hover:text-white">Dashboard</Link>
              <span className="mx-2">&gt;</span>
              <span className="text-slate-200">{displayProjectName}</span>
            </div>
            <div className="flex flex-wrap items-center gap-2 mb-2">
              {projectNameEditing ? (
                <input
                  value={projectNameDraft}
                  onChange={(e) => setProjectNameDraft(e.target.value)}
                  onBlur={handleRenameProject}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") void handleRenameProject();
                    if (e.key === "Escape") {
                      setProjectNameDraft(estimate.projectName);
                      setProjectNameEditing(false);
                    }
                  }}
                  className="w-full max-w-2xl rounded-md border border-slate-700 bg-slate-900 px-3 py-2 text-2xl font-bold text-white"
                />
              ) : (
                <button onClick={() => setProjectNameEditing(true)} className="text-left text-3xl font-bold tracking-tight hover:text-blue-300" title="Click to rename">
                  {displayProjectName}
                </button>
              )}
              <span className="px-2 py-0.5 bg-blue-500/10 border border-blue-500/20 rounded text-[10px] font-bold text-blue-400 uppercase tracking-widest">
                {estimate.status}
              </span>
              {exportReadinessPct === 0 && (
                <span className="px-2 py-0.5 rounded-md border border-amber-400/40 bg-amber-500/15 text-[10px] font-bold uppercase tracking-wide text-amber-300">
                  Draft — Needs Review
                </span>
              )}
            </div>
            {!!uploadedFileNames.length && (
              <p className="text-xs text-slate-400">Files: {uploadedFileNames.join(", ")}</p>
            )}
            <p className="text-slate-500 text-sm mt-1">Created {new Date(estimate.createdAt).toLocaleDateString()}</p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <div className="bg-slate-900 border border-white/5 rounded-lg p-1 flex">
              <button 
                onClick={() => setIsContractorMode(true)}
                className={`px-4 py-1.5 rounded-md text-sm font-medium transition-all ${isContractorMode ? "bg-blue-600 text-white shadow-lg" : "text-slate-400 hover:text-white"}`}
              >
                👷 Contractor
              </button>
              <button 
                onClick={() => setIsContractorMode(false)}
                className={`px-4 py-1.5 rounded-md text-sm font-medium transition-all ${!isContractorMode ? "bg-blue-600 text-white shadow-lg" : "text-slate-400 hover:text-white"}`}
              >
                🤝 Customer
              </button>
            </div>
            <div className="bg-slate-900 border border-white/5 rounded-lg p-1 flex">
              <button 
                onClick={() => setViewMode("2d")}
                className={`px-4 py-1.5 rounded-md text-sm font-medium transition-all ${viewMode === "2d" ? "bg-blue-600 text-white shadow-lg" : "text-slate-400 hover:text-white"}`}
              >
                📝 Estimate
              </button>
              <button 
                onClick={() => setViewMode("subcontractors")}
                className={`px-4 py-1.5 rounded-md text-sm font-medium transition-all ${viewMode === "subcontractors" ? "bg-blue-600 text-white shadow-lg" : "text-slate-400 hover:text-white"}`}
              >
                👷 Sub-Contractors
              </button>
              <button 
                onClick={() => setViewMode("schedule")}
                className={`px-4 py-1.5 rounded-md text-sm font-medium transition-all ${viewMode === "schedule" ? "bg-blue-600 text-white shadow-lg" : "text-slate-400 hover:text-white"}`}
              >
                📅 Schedule
              </button>
              <button 
                onClick={() => setViewMode("change-orders")}
                className={`px-4 py-1.5 rounded-md text-sm font-medium transition-all ${viewMode === "change-orders" ? "bg-blue-600 text-white shadow-lg" : "text-slate-400 hover:text-white"}`}
              >
                📋 Change Orders
              </button>
              <button 
                onClick={() => setViewMode("outcomes")}
                className={`px-4 py-1.5 rounded-md text-sm font-medium transition-all ${viewMode === "outcomes" ? "bg-blue-600 text-white shadow-lg" : "text-slate-400 hover:text-white"}`}
              >
                🏁 Outcomes
              </button>
              <button 
                onClick={() => setViewMode("financials")}
                className={`px-4 py-1.5 rounded-md text-sm font-medium transition-all ${viewMode === "financials" ? "bg-blue-600 text-white shadow-lg" : "text-slate-400 hover:text-white"}`}
              >
                💰 Financials
              </button>
              <button 
                onClick={() => setViewMode("3d")}
                className={`px-4 py-1.5 rounded-md text-sm font-medium transition-all ${viewMode === "3d" ? "bg-blue-600 text-white shadow-lg" : "text-slate-400 hover:text-white"}`}
              >
                🧊 3D Viewer
              </button>
              {lots.length > 0 && (
                <button 
                  onClick={() => setViewMode("lots")}
                  className={`px-4 py-1.5 rounded-md text-sm font-medium transition-all ${viewMode === "lots" ? "bg-blue-600 text-white shadow-lg" : "text-slate-400 hover:text-white"}`}
                >
                  🏘️ Lots ({lots.length})
                </button>
              )}
            </div>
            {editHistory.length > 0 && (
              <button onClick={handleUndo} className="px-4 py-2 bg-slate-900 border border-white/5 text-slate-300 rounded-lg text-sm hover:text-white hover:bg-slate-800 transition-all">
                ↩ Undo ({editHistory.length})
              </button>
            )}
            <button onClick={() => setShowDashboard(!showDashboard)} className="px-4 py-2 bg-blue-600/10 border border-blue-500/20 text-blue-400 rounded-lg text-sm hover:bg-blue-600/20 transition-all">
              {showDashboard ? "Hide" : "Show"} Dashboard
            </button>
            <button 
              onClick={handleSave} 
              disabled={saving}
              className="px-6 py-2 bg-blue-600 text-white rounded-lg text-sm font-bold hover:bg-blue-700 transition-all shadow-lg shadow-blue-600/20 disabled:opacity-50"
            >
              {saving ? "Saving..." : "💾 Save Changes"}
            </button>
            <SendToQuickBooks estimateId={id} projectName={estimate.projectName} />
          </div>
        </div>

        {/* Hero Card */}
        <div className="bg-slate-900/50 border border-white/5 rounded-2xl p-8 mb-8 backdrop-blur-sm">
          <div className="grid grid-cols-2 md:grid-cols-5 gap-8">
            <div className="text-center md:text-left">
              <p className="text-[10px] font-bold text-slate-500 uppercase tracking-widest">Total Area</p>
              <p className="text-3xl font-bold mt-1">{totalSF.toLocaleString()} <span className="text-sm font-medium text-slate-500">SF</span></p>
            </div>
            <div className="text-center md:text-left border-l border-white/5 pl-8">
              <p className="text-[10px] font-bold text-slate-500 uppercase tracking-widest">Line Items</p>
              <p className="text-3xl font-bold mt-1">{estimate.lineItems.length}</p>
            </div>
            <div className="text-center md:text-left border-l border-white/5 pl-8">
              <p className="text-[10px] font-bold text-slate-500 uppercase tracking-widest">Confidence</p>
              <div className="mt-1 flex items-center gap-2">
                <span className={`w-3 h-3 rounded-full ${estimate.confidence >= 0.9 ? 'bg-green-500' : 'bg-yellow-500'}`}></span>
                <span className="text-3xl font-bold">{Math.round((estimate.confidence || 0) * 100)}%</span>
              </div>
            </div>
            <div className="text-center md:text-left border-l border-white/5 pl-8">
              <p className="text-[10px] font-bold text-slate-500 uppercase tracking-widest">Risk Spread</p>
              <p className="text-sm font-medium text-slate-300 mt-2">
                ${estimate.lowRange?.toLocaleString()} — ${estimate.highRange?.toLocaleString()}
              </p>
            </div>
            <div className="text-center md:text-right border-l border-white/5 pl-8">
              <p className="text-[10px] font-bold text-slate-500 uppercase tracking-widest">Total Bid</p>
              <p className="text-4xl font-bold text-blue-500 mt-1">${estimate.total.toLocaleString()}</p>
            </div>
          </div>
        </div>

        {councilReport && (
          <div className="mb-6 rounded-2xl border border-blue-500/20 bg-slate-900/40 overflow-hidden">
            <button
              onClick={() => setCouncilOpen((v) => !v)}
              className="w-full px-4 py-3 flex items-center justify-between text-left hover:bg-slate-900/70 transition"
            >
              <div>
                <p className="text-xs font-bold uppercase tracking-widest text-blue-400">Review Council</p>
                <p className="text-sm text-slate-200 mt-1">
                  Score {councilReport.readinessScore}/100 · Recommendation: {councilReport.recommendation}
                </p>
              </div>
              <span className="text-slate-400 text-sm">{councilOpen ? "Hide" : "Show"}</span>
            </button>
            {councilOpen && (
              <div className="px-4 pb-4 border-t border-white/5">
                <p className="text-[11px] text-slate-500 mt-3">
                  Updated {new Date(councilReport.createdAt).toLocaleString()}
                </p>
                <div className="mt-3 space-y-2">
                  {councilReport.findings.slice(0, 8).map((finding, idx) => (
                    <div key={`${finding.code}-${idx}`} className="text-sm text-slate-300">
                      <span className="text-slate-500 uppercase text-[10px] mr-2">{finding.source}</span>
                      <span className={`mr-2 ${finding.severity === "critical" ? "text-red-400" : finding.severity === "warning" ? "text-amber-400" : "text-blue-400"}`}>
                        {finding.severity}
                      </span>
                      {finding.message}
                    </div>
                  ))}
                </div>
                {councilReport.actionItems.length > 0 && (
                  <div className="mt-3">
                    <p className="text-[11px] font-semibold text-slate-400 uppercase tracking-widest">Action Items</p>
                    <ul className="list-disc list-inside text-sm text-slate-300 mt-1 space-y-1">
                      {councilReport.actionItems.slice(0, 6).map((item, idx) => (
                        <li key={`${item}-${idx}`}>{item}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {estimatedBlockingZeroCount > 0 && (
          <div className="mb-6 rounded-2xl border border-amber-500/30 bg-amber-500/10 p-4 text-amber-200">
            <p className="font-semibold text-sm mb-1">⚠️ Estimated Cost Gaps Need Review</p>
            <p className="text-sm text-amber-100/90">
              {estimatedBlockingZeroCount} line item(s) are currently $0/$Missing and are treated as critical scope gaps.
              Review each before export and either assign a unit cost or confirm as a true free scope (e.g., scope excluded).
            </p>
          </div>
        )}

        {/* Dashboard / 3D Viewer / Lots Toggle */}
        {viewMode === "3d" ? (
          <div className="bg-slate-900 border border-white/5 rounded-2xl overflow-hidden mb-8 relative group">
            {lots.length > 0 ? (
              <Site3DViewer
                lineItems={estimate.lineItems}
                projectName={estimate.projectName}
                rooms={estimate.rooms.map((r) => ({
                  ...r,
                  id: r.id,
                  name: r.name,
                  area: r.area,
                }))}
              />
            ) : (
              <div className="h-[600px]">
                <FloorPlan3DViewer
                  rooms={estimate.rooms.map((r, i) => ({
                    name: r.name,
                    area: r.area,
                    position: [i * 3 - (estimate.rooms.length * 1.5), 0] as [number, number],
                  }))}
                  walls={generateSampleHouse().walls}
                  lineItems={estimate.lineItems}
                  showMeasurements={true}
                />
              </div>
            )}
          </div>
        ) : viewMode === "outcomes" ? (
          <div className="bg-slate-900 border border-white/5 rounded-2xl overflow-hidden mb-8 p-8">
            <h2 className="text-2xl font-bold text-white mb-6">Bid Outcomes</h2>
            <div className="grid gap-6 md:grid-cols-2">
              <div className="bg-slate-800/50 border border-white/5 rounded-xl p-6">
                <h3 className="text-lg font-semibold text-slate-200 mb-4">Record Outcome</h3>
                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium text-slate-400 mb-1">Status</label>
                    <select
                      value={outcomeForm.outcome}
                      onChange={(e) => setOutcomeForm({ ...outcomeForm, outcome: e.target.value as any })}
                      className="w-full bg-slate-900 border border-white/10 rounded-lg px-3 py-2 text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                    >
                      <option value="pending">Pending / No Bid</option>
                      <option value="won">Won (Awarded)</option>
                      <option value="lost">Lost</option>
                    </select>
                  </div>
                  {(outcomeForm.outcome === "won" || outcomeForm.outcome === "lost") && (
                    <div>
                      <label className="block text-sm font-medium text-slate-400 mb-1">
                        {outcomeForm.outcome === "won" ? "Awarded Price ($)" : "Winning Bid Price ($) (Optional)"}
                      </label>
                      <input
                        type="number"
                        value={outcomeForm.awardedPrice}
                        onChange={(e) => setOutcomeForm({ ...outcomeForm, awardedPrice: e.target.value })}
                        className="w-full bg-slate-900 border border-white/10 rounded-lg px-3 py-2 text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                        placeholder="e.g. 45000"
                      />
                    </div>
                  )}
                  <div>
                    <label className="block text-sm font-medium text-slate-400 mb-1">Notes</label>
                    <textarea
                      value={outcomeForm.notes}
                      onChange={(e) => setOutcomeForm({ ...outcomeForm, notes: e.target.value })}
                      className="w-full bg-slate-900 border border-white/10 rounded-lg px-3 py-2 text-white focus:outline-none focus:ring-2 focus:ring-blue-500 h-24"
                      placeholder="Why did we win/lose? Competitor info, client feedback..."
                    />
                  </div>
                  <button
                    onClick={handleRecordOutcome}
                    disabled={outcomeSaving}
                    className="w-full bg-blue-600 hover:bg-blue-500 text-white font-medium py-2 rounded-lg transition-colors disabled:opacity-50"
                  >
                    {outcomeSaving ? "Saving..." : "Save Outcome"}
                  </button>
                </div>
              </div>
              <div className="bg-slate-800/50 border border-white/5 rounded-xl p-6 flex flex-col items-center justify-center text-center">
                <div className="w-16 h-16 bg-blue-500/10 text-blue-400 rounded-full flex items-center justify-center text-3xl mb-4">
                  📊
                </div>
                <h3 className="text-lg font-semibold text-slate-200 mb-2">Outcome Tracking</h3>
                <p className="text-slate-400 text-sm">
                  Record your bid results here. Winning and losing bids will automatically update your global Win Rate and historical pricing models to make future estimates more competitive.
                </p>
              </div>
            </div>
          </div>
        ) : viewMode === "subcontractors" ? (
          <div className="bg-slate-900 border border-white/5 rounded-2xl overflow-hidden mb-8 p-8 flex flex-col items-center justify-center min-h-[400px] text-center">
            <div className="text-5xl mb-4">👷‍♂️</div>
            <h2 className="text-2xl font-bold text-white mb-2">Sub-Contractor ITB Management</h2>
            <p className="text-slate-400 max-w-lg mb-6">
              Invite subs, compare bids, and select winners for trade packages directly within this estimate. 
              Coming soon.
            </p>
            <button disabled className="px-6 py-2 bg-slate-800 text-slate-500 rounded-lg font-medium cursor-not-allowed">
              Create Trade Package
            </button>
          </div>
        ) : viewMode === "schedule" ? (
          <div className="mb-8 relative">
            <ScheduleAudit 
              estimate={estimate} 
              onUpdateEstimate={(updates) => setEstimate(prev => prev ? { ...prev, ...updates } : prev)}
            />
          </div>
        ) : viewMode === "change-orders" ? (
          <div className="mb-8 relative">
            <ChangeOrdersPanel 
              estimate={estimate} 
              onUpdateEstimate={(updates) => setEstimate(prev => prev ? { ...prev, ...updates } : prev)}
            />
          </div>
        ) : viewMode === "financials" ? (
          <div className="mb-8 relative">
            <FinancialAudit 
              estimate={estimate} 
              onUpdateItem={handleUpdateItem}
            />
          </div>
        ) : viewMode === "lots" ? (
          <div className="mb-8 relative">
            <LotGrid
              lots={lots}
              lineItems={estimate.lineItems}
              selectedLotId={selectedLotId}
              onSelectLot={setSelectedLotId}
              onEnvelopeChange={handleEnvelopeChange}
            />
            
            {/* Lot Drilldown Slide-over */}
            {selectedLotId && (() => {
              const selectedLot = lots.find(l => l.id === selectedLotId);
              if (!selectedLot) return null;
              return (
                <div className="fixed inset-y-0 right-0 z-50 flex items-start pt-24 pr-6">
                  <div className="animate-in slide-in-from-right duration-300">
                    <LotDrilldownPanel
                      lot={selectedLot}
                      lineItems={estimate.lineItems}
                      allLots={lots}
                      onClose={() => setSelectedLotId(null)}
                      onEnvelopeChange={handleEnvelopeChange}
                    />
                  </div>
                  <div 
                    className="fixed inset-0 bg-slate-950/60 backdrop-blur-sm -z-10"
                    onClick={() => setSelectedLotId(null)}
                  />
                </div>
              );
            })()}
          </div>
        ) : (
          showDashboard && <ValidationDashboard lineItems={estimate.lineItems} approved={Object.fromEntries(Object.entries(approved).map(([k, v]) => [k, !!v]))} />
        )}

        {/* Room List (Small Cards) */}
        <div className="mb-8 overflow-x-auto">
          <div className="flex gap-4 pb-2">
            {estimate.rooms.map((room) => (
              <div key={room.id} className="min-w-[200px] bg-slate-900/40 border border-white/5 rounded-xl p-4">
                <h3 className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-2">{room.name}</h3>
                <div className="flex justify-between items-end">
                  <p className="text-xl font-bold">{room.area.toLocaleString()} <span className="text-[10px] text-slate-600">SF</span></p>
                  <p className="text-[10px] text-slate-500">{room.doors}D / {room.windows}W</p>
                </div>
              </div>
            ))}
            <div className="min-w-[240px] bg-slate-900/40 border border-white/5 rounded-xl p-4">
              <h3 className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-2">Selected Item</h3>
              {selectedItem ? (
                <>
                  <p className="text-sm text-slate-200">{selectedItem.description}</p>
                  <p className="mt-2 text-xs text-slate-500">
                    {selectedItem.category} · {selectedItem.unit} · {selectedItem.quantity.toLocaleString()}
                  </p>
                  <p className="mt-2 text-lg font-bold text-blue-300">${selectedItem.totalCost.toLocaleString()}</p>
                  <p className="text-[11px] text-slate-500 mt-1">
                    Confidence: {Math.round((selectedItem.confidence || 0) * 100)}%
                  </p>
                  <button
                    onClick={() => setSelectedItemId(null)}
                    className="mt-2 text-[11px] text-red-400 hover:text-red-300"
                  >
                    Clear
                  </button>
                </>
              ) : (
                <p className="text-sm text-slate-500">Click a line item row to inspect costs, then adjust if needed.</p>
              )}
            </div>
          </div>
        </div>

        {/* Add Missing Line Item */}
        <div className="mb-8 bg-slate-900/40 border border-white/5 rounded-2xl p-4">
          <h3 className="text-sm font-semibold text-slate-200 mb-3">Add Missing Line Item</h3>
          <div className="grid grid-cols-1 md:grid-cols-6 gap-3">
            <input
              value={newItemForm.description}
              onChange={(e) => setNewItemForm((prev) => ({ ...prev, description: e.target.value }))}
              placeholder="Description"
              className="md:col-span-2 px-3 py-2 rounded-lg bg-slate-950 border border-white/10 text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <input
              value={newItemForm.category}
              onChange={(e) => setNewItemForm((prev) => ({ ...prev, category: e.target.value }))}
              placeholder="Category"
              className="px-3 py-2 rounded-lg bg-slate-950 border border-white/10 text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <input
              value={newItemForm.quantity}
              onChange={(e) => setNewItemForm((prev) => ({ ...prev, quantity: e.target.value }))}
              placeholder="Qty"
              type="number"
              step="0.01"
              className="px-3 py-2 rounded-lg bg-slate-950 border border-white/10 text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <input
              value={newItemForm.unit}
              onChange={(e) => setNewItemForm((prev) => ({ ...prev, unit: e.target.value }))}
              placeholder="Unit"
              className="px-3 py-2 rounded-lg bg-slate-950 border border-white/10 text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <div className="flex gap-2">
              <input
                value={newItemForm.unitCost}
                onChange={(e) => setNewItemForm((prev) => ({ ...prev, unitCost: e.target.value }))}
                placeholder="Unit Cost"
                type="number"
                step="0.01"
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-white/10 text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <button
                onClick={handleAddManualItem}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700"
              >
                + Add
              </button>
            </div>
          </div>
          <p className="text-[11px] text-slate-500 mt-2">Missing scope item? Add it here; it will be flagged for verification before export.</p>
        </div>

        {/* Estimate Table */}
        <div className="bg-slate-900/40 border border-white/5 rounded-2xl overflow-hidden mb-12">
          <div className="px-4 sm:px-6 py-4 border-b border-white/5 flex items-center justify-between bg-slate-900/60">
                        <h2 className="text-lg font-bold">Line Item Breakdown</h2>
            <div className="flex items-center gap-4">
              <select value={tradeFilter} onChange={(e) => setTradeFilter(e.target.value)} className="bg-slate-900 border border-white/10 rounded px-2 py-1 text-sm text-white focus:outline-none">
                <option value="All">All Trades</option>
                {Array.from(new Set(estimate.lineItems.map(i => i.category))).map(cat => (
                  <option key={cat} value={cat}>{cat}</option>
                ))}
              </select>
              <p className="text-xs text-slate-500 italic hidden sm:block">Click quantity or unit cost to edit · Enter to save · Tab to move</p>
            </div>
          </div>

          {estimate.lineItems.length === 0 ? (
            <div className="p-8 text-center text-slate-400 text-sm">No line items yet. Upload clearer plans or add a manual item to start your estimate.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-[900px] w-full text-left border-collapse text-sm">
                <thead>
                  <tr className="border-b border-white/5 text-[10px] font-bold text-slate-500 uppercase tracking-widest">
                    <th className="px-3 py-2 w-10 text-center">Lock</th>
                    <th className="px-3 py-2">Description</th>
                    <th className="px-3 py-2 text-right">Quantity</th>
                    <th className="px-3 py-2">Unit</th>
                    <th className="px-3 py-2 text-right">Unit Cost</th>
                    <th className="px-3 py-2 text-right">Total</th>
                    <th className="px-3 py-2 text-center">Confidence</th>
                    <th className="px-3 py-2 text-center">Verification</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {Object.keys(groupedItems).sort().map((category) => (
                    <EditableCategory
                      key={category}
                      category={category}
                      items={groupedItems[category]}
                      approved={approved}
                      lockedItems={lockedItems}
                      manualValues={manualValues}
                      selectedItemId={selectedItemId}
                      onSelectItem={setSelectedItemId}
                      onUpdateItem={handleUpdateItem}
                      onToggleCategory={() => setCollapsedCategories((prev) => ({ ...prev, [category]: !prev[category] }))}
                      collapsed={!!collapsedCategories[category]}
                      onLockItem={(itemId: string) =>
                        setLockedItems((p) => ({ ...p, [itemId]: !p[itemId] }))
                      }
                      onApprove={handleApprove}
                      onManualValueChange={(itemId: string, val: string) =>
                        setManualValues((p) => ({ ...p, [itemId]: val }))
                      }
                      isContractorMode={isContractorMode}
                      markupDistributed={!!estimate.markupDistributed}
                    />
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <div className="p-8 bg-slate-900/60 border-t border-white/5">
            <div className="flex flex-col md:flex-row justify-between items-start gap-8">
              {isContractorMode ? (
                <div className="bg-slate-900/40 p-4 rounded-xl border border-white/5 w-full max-w-sm">
                  <h3 className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-4">Financial Settings</h3>
                  <div className="space-y-4">
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="block text-xs text-slate-400 mb-1">Overhead (%)</label>
                        <input 
                          type="number"
                          value={estimate.markup}
                          onChange={(e) => handleUpdateMarkup(Number(e.target.value))}
                          className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-white/10 text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-slate-400 mb-1">Profit (%)</label>
                        <input 
                          type="number"
                          value={estimate.profit || 0}
                          onChange={(e) => handleUpdateProfit(Number(e.target.value))}
                          className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-white/10 text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                      </div>
                    </div>
                    
                    <div className="pt-2">
                      {!estimate.markupDistributed ? (
                        <button 
                          onClick={handleDistributeMarkup}
                          className="w-full py-2 bg-blue-600/20 text-blue-400 border border-blue-500/30 rounded-lg text-xs font-bold hover:bg-blue-600/30 transition-all"
                        >
                          📦 Distribute Margin to Items
                        </button>
                      ) : (
                        <button 
                          onClick={handleUndistributeMarkup}
                          className="w-full py-2 bg-orange-600/20 text-orange-400 border border-orange-500/30 rounded-lg text-xs font-bold hover:bg-orange-600/30 transition-all"
                        >
                          ↩ Undistribute Margin
                        </button>
                      )}
                      <p className="text-[10px] text-slate-500 mt-2 italic">
                        {estimate.markupDistributed 
                          ? "Overhead & Profit are currently bundled into unit costs." 
                          : "Distributing margin hides it from the customer report."}
                      </p>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="w-full max-w-sm">
                   {/* Placeholder to keep alignment */}
                </div>
              )}

              <div className="max-w-xs w-full space-y-3">
                {isContractorMode || !estimate.markupDistributed ? (
                  <>
                    <div className="flex justify-between text-slate-400 text-sm">
                      <span>Subtotal</span>
                      <span className="font-mono text-slate-200">${estimate.subtotal.toLocaleString()}</span>
                    </div>
                    <div className="flex justify-between text-slate-400 text-sm">
                      <span>Overhead ({estimate.markup}%)</span>
                      <span className="font-mono text-slate-200">${((estimate.subtotal * estimate.markup) / 100).toLocaleString()}</span>
                    </div>
                    {isContractorMode && (
                      <div className="flex justify-between text-slate-400 text-sm">
                        <span>Profit ({estimate.profit || 0}%)</span>
                        <span className="font-mono text-slate-200">${((estimate.subtotal * (estimate.profit || 0)) / 100).toLocaleString()}</span>
                      </div>
                    )}
                  </>
                ) : (
                  <div className="flex justify-between text-slate-400 text-sm italic">
                    <span>Pricing includes all applicable fees and overhead.</span>
                  </div>
                )}
                <div className="flex justify-between text-xl font-bold pt-4 border-t border-white/10">
                  <span>Total Bid</span>
                  <span className="text-blue-500 font-mono">${estimate.total.toLocaleString()}</span>
                </div>
                {estimate.markupDistributed && isContractorMode && (
                  <div className="pt-2 text-[10px] text-blue-400/70 text-right">
                    Revenue: ${(estimate.total - (estimate.lineItems.reduce((s, i) => s + (i.baseTotalCost || i.totalCost), 0))).toLocaleString()}
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>

        {/* Approval + Timeline */}
        <div className="mb-28 p-4 rounded-xl border border-white/10 bg-slate-900/70">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-[10px] uppercase tracking-widest text-slate-500 font-bold">Approval Status</p>
              <p className={`text-sm font-semibold ${approval?.approved_at ? "text-emerald-400" : "text-amber-400"}`}>
                {approval?.approved_at ? `Approved ${new Date(approval.approved_at).toLocaleString()}` : "Pending approval"}
              </p>
              {approval?.reason && <p className="text-xs text-slate-400">Reason: {approval.reason}</p>}
            </div>
            <button
              onClick={handleApproveEstimate}
              disabled={!canExport || approving}
              className="px-4 py-2 rounded-lg bg-emerald-600 text-white text-sm font-semibold disabled:opacity-50"
            >
              {approving ? "Approving..." : approval?.approved_at ? "Re-approve" : "Approve Estimate"}
            </button>
          </div>
          <div className="mt-3">
            <p className="text-[10px] uppercase tracking-widest text-slate-500 font-bold mb-1">Recent Changes</p>
            <ul className="text-xs text-slate-300 space-y-1">
              {changeEvents.slice(0, 3).map((event) => (
                <li key={String(event.id)}>
                  {event.event_type} · {new Date(event.created_at).toLocaleString()}
                </li>
              ))}
              {changeEvents.length === 0 && <li className="text-slate-500">No events yet.</li>}
            </ul>
          </div>
        </div>

        {/* Export/Action Bar */}
        <div className="fixed bottom-8 left-1/2 -translate-x-1/2 bg-slate-900/90 border border-white/10 backdrop-blur-xl px-8 py-4 rounded-2xl shadow-2xl flex items-center gap-6 z-40">
           <div className="flex items-center gap-3 pr-6 border-r border-white/10">
              <div className="text-right">
                <p className="text-[10px] font-bold text-slate-500 uppercase">Export Readiness</p>
                <div className="flex items-center gap-2 justify-end">
                  <p className={`text-sm font-bold ${canExport ? 'text-green-500' : 'text-yellow-500'}`}>
                    {canExport ? "Fully Verified" : `${flaggedItems.length - Object.values(approved).filter(Boolean).length} Left to Verify`}
                  </p>
                  {exportReadinessPct === 0 && (
                    <span className="px-2 py-0.5 rounded-md border border-amber-400/40 bg-amber-500/15 text-[10px] font-bold uppercase tracking-wide text-amber-300">
                      Draft — Needs Review
                    </span>
                  )}
                </div>
              </div>
              <div className="w-12 h-12 rounded-full border-4 border-white/5 flex items-center justify-center text-xs font-bold relative">
                <svg className="w-full h-full -rotate-90">
                  <circle cx="24" cy="24" r="20" fill="transparent" stroke="currentColor" strokeWidth="4" className="text-blue-500/20" />
                  <circle cx="24" cy="24" r="20" fill="transparent" stroke="currentColor" strokeWidth="4" strokeDasharray={`${(exportReadinessPct / 100) * 125.6} 125.6`} className="text-blue-500" />
                </svg>
                <span className="absolute">{exportReadinessPct}%</span>
              </div>
           </div>
           <div className="flex gap-3">
             <button disabled={!approvalReady} onClick={() => window.open(`/api/estimate/${estimate.id}/proposal?format=html`, '_blank')} className="px-6 py-2.5 bg-blue-600 text-white rounded-xl font-bold text-sm hover:bg-blue-700 disabled:opacity-30 disabled:grayscale transition-all shadow-lg shadow-blue-600/20">📄 Web Proposal</button>
             <button disabled={!approvalReady} onClick={handleExportPDF} className="px-6 py-2.5 bg-slate-800 text-white rounded-xl font-bold text-sm hover:bg-slate-700 disabled:opacity-30 transition-all">📄 PDF</button>
             <button disabled={!approvalReady} onClick={handleExportCSV} className="px-6 py-2.5 bg-slate-800 text-white rounded-xl font-bold text-sm hover:bg-slate-700 disabled:opacity-30 transition-all">📊 CSV</button>
             <div className="relative group">
               <button disabled={!approvalReady} className="px-6 py-2.5 bg-slate-800 text-white rounded-xl font-bold text-sm hover:bg-slate-700 disabled:opacity-30 transition-all">📧 Email Draft ▼</button>
               <div className="absolute bottom-full left-0 mb-2 hidden group-hover:block w-48 bg-slate-800 border border-white/10 rounded-xl shadow-xl overflow-hidden z-50">
                 <button onClick={() => handleEmailDraft('gmail')} className="w-full text-left px-4 py-3 text-sm text-slate-200 hover:bg-slate-700 transition-colors">Gmail</button>
                 <button onClick={() => handleEmailDraft('outlook')} className="w-full text-left px-4 py-3 text-sm text-slate-200 hover:bg-slate-700 transition-colors">Outlook</button>
                 <button onClick={() => handleEmailDraft('default')} className="w-full text-left px-4 py-3 text-sm text-slate-200 hover:bg-slate-700 transition-colors">Default Mail App</button>
               </div>
             </div>
           </div>
        </div>

        {/* Modals */}
        {outcomeOpen && (
          <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center z-[100] p-6">
            <div className="bg-slate-900 border border-white/10 rounded-2xl max-w-md w-full p-6">
              <h3 className="text-lg font-bold text-white mb-4">Record Bid Outcome</h3>
              <p className="text-xs text-slate-400 mb-4">Estimate ID: {estimate.id}</p>

              <div className="space-y-3">
                <select
                  value={outcomeForm.outcome}
                  onChange={(e) => setOutcomeForm((prev) => ({ ...prev, outcome: e.target.value as "won" | "lost" | "no_bid" | "pending" }))}
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-white/10 text-sm text-slate-200"
                >
                  <option value="pending">Pending</option>
                  <option value="won">Won</option>
                  <option value="lost">Lost</option>
                  <option value="no_bid">No Bid</option>
                </select>

                <input
                  value={outcomeForm.awardedPrice}
                  onChange={(e) => setOutcomeForm((prev) => ({ ...prev, awardedPrice: e.target.value }))}
                  placeholder="Awarded Price (optional)"
                  type="number"
                  min="0"
                  step="0.01"
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-white/10 text-sm text-slate-200"
                />

                <textarea
                  value={outcomeForm.notes}
                  onChange={(e) => setOutcomeForm((prev) => ({ ...prev, notes: e.target.value }))}
                  placeholder="Notes (optional)"
                  rows={3}
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-white/10 text-sm text-slate-200"
                />
              </div>

              <div className="mt-5 flex justify-end gap-3">
                <button
                  onClick={() => setOutcomeOpen(false)}
                  className="px-4 py-2 text-sm rounded-lg border border-white/15 text-slate-300 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  onClick={handleRecordOutcome}
                  disabled={outcomeSaving}
                  className="px-4 py-2 text-sm rounded-lg bg-emerald-600 text-white hover:bg-emerald-700 disabled:opacity-60"
                >
                  {outcomeSaving ? "Saving..." : "Save Outcome"}
                </button>
              </div>
            </div>
          </div>
        )}

        {securityModal && (
          <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-md flex items-center justify-center z-[100] p-6">
            <div className="bg-slate-900 border border-white/10 rounded-2xl shadow-2xl max-w-lg w-full p-8 animate-in fade-in zoom-in duration-300">
              <div className="w-12 h-12 bg-red-500/20 border border-red-500/30 rounded-full flex items-center justify-center mb-6">
                 <span className="text-2xl">🚨</span>
              </div>
              <h3 className="text-xl font-bold text-white mb-3">Security & Quality Audit</h3>
              <p className="text-slate-400 leading-relaxed mb-8">{securityModal}</p>
              <button onClick={() => setSecurityModal(null)} className="w-full py-4 bg-blue-600 hover:bg-blue-700 text-white font-bold rounded-xl transition-all">Acknowledge Verification</button>
            </div>
          </div>
        )}

        <div className="mt-8 text-center">
          <Link href="/" className="text-blue-600 hover:underline font-medium">
            ← Back to Home
          </Link>
        </div>

      </div>

      <AgentPanel lineItems={estimate.lineItems} projectName={estimate.projectName} estimateId={estimate.id} onUpdateItem={handleUpdateItem} onAddItem={handleAddItem} onRemoveItem={handleRemoveItem} onBulkUpdate={(items) => setEstimate(p => p ? {...p, lineItems: items} : p)} isOpen={chatOpen} onToggle={() => setChatOpen(!chatOpen)} />
    </div>
  );
}

interface EditableCategoryProps {
  category: string;
  items: LineItem[];
  approved: Record<string, string | boolean>;
  lockedItems: Record<string, boolean>;
  manualValues: Record<string, string>;
  selectedItemId: string | null;
  onSelectItem: (itemId: string | null) => void;
  onUpdateItem: (id: string, updates: Partial<LineItem>) => void;
  onToggleCategory: () => void;
  collapsed: boolean;
  onLockItem: (id: string) => void;
  onApprove: (item: LineItem) => void;
  onManualValueChange: (id: string, val: string) => void;
  isContractorMode: boolean;
  markupDistributed: boolean;
}

function EditableCategory({ category, items, collapsed, onToggleCategory, ...props }: EditableCategoryProps) {
  return (
    <>
      <tr className="bg-slate-900/50">
        <td colSpan={8} className="px-3 py-2">
          <button onClick={onToggleCategory} className="inline-flex min-h-11 items-center gap-2 text-[11px] font-black text-blue-400 uppercase tracking-widest hover:text-blue-300">
            <span>{collapsed ? "▶" : "▼"}</span>
            {category}
            <span className="text-slate-500 normal-case font-medium">({items.length})</span>
          </button>
        </td>
      </tr>
      {!collapsed && items.map((item, index) => (
        <EditableLineItem
          key={item.id}
          item={item}
          rowStriped={index % 2 === 1}
          selected={props.selectedItemId === item.id}
          onSelect={props.onSelectItem}
          onUpdate={props.onUpdateItem}
          onLock={props.onLockItem}
          isLocked={!!props.lockedItems[item.id]}
          approved={!!props.approved[item.id]}
          onApprove={props.onApprove}
          manualValue={props.manualValues[item.id] || ""}
          onManualValueChange={props.onManualValueChange}
          isContractorMode={props.isContractorMode}
          markupDistributed={props.markupDistributed}
          dark
        />
      ))}
    </>
  );
}
