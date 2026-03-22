"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import type { LineItem } from "@/types/estimate";

interface EditableLineItemProps {
  item: LineItem;
  rowStriped?: boolean;
  onUpdate: (id: string, updates: Partial<LineItem>) => void;
  onLock: (id: string) => void;
  isLocked: boolean;
  approved: boolean | string;
  onApprove: (item: LineItem) => void;
  manualValue: string;
  onManualValueChange: (id: string, value: string) => void;
  onSelect?: (itemId: string) => void;
  selected?: boolean;
  dark?: boolean;
  isContractorMode?: boolean;
  markupDistributed?: boolean;
}

type EditingField = "description" | "quantity" | "unitCost" | null;

export function EditableLineItem({
  item,
  onUpdate,
  rowStriped = false,
  onLock,
  isLocked,
  approved,
  onApprove,
  manualValue,
  onManualValueChange,
  onSelect,
  selected,
  dark = false,
  isContractorMode = true,
  markupDistributed = false,
}: EditableLineItemProps) {
  const [editing, setEditing] = useState<EditingField>(null);
  const [editValue, setEditValue] = useState("");
  const [originalValue, setOriginalValue] = useState<string | number>("");
  const [showValidation, setShowValidation] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (editing && inputRef.current) {
      inputRef.current.focus();
      inputRef.current.select();
    }
  }, [editing]);

  const startEdit = (field: EditingField) => {
    if (isLocked || !field) return;
    setEditing(field);
    const val = field === "description" ? item.description :
                field === "quantity" ? item.quantity :
                item.unitCost;
    setOriginalValue(val);
    setEditValue(String(val));
  };

  const commitEdit = useCallback(() => {
    if (!editing) return;
    if (editing === "description") {
      const trimmed = editValue.trim();
      if (trimmed && trimmed !== item.description) {
        onUpdate(item.id, { description: trimmed, source: "adjusted" });
      }
    } else {
      const numVal = parseFloat(editValue);
      if (!isNaN(numVal) && numVal >= 0) {
        if (editing === "quantity" && numVal !== item.quantity) {
          onUpdate(item.id, {
            quantity: numVal,
            totalCost: Math.round(numVal * item.unitCost * 100) / 100,
            source: "adjusted",
          });
        } else if (editing === "unitCost" && numVal !== item.unitCost) {
          onUpdate(item.id, {
            unitCost: numVal,
            totalCost: Math.round(item.quantity * numVal * 100) / 100,
            source: "adjusted",
          });
        }
      }
    }
    setEditing(null);
  }, [editing, editValue, item, onUpdate]);

  const cancelEdit = () => {
    setEditing(null);
    setEditValue(String(originalValue));
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter") commitEdit();
    if (e.key === "Escape") cancelEdit();
    if (e.key === "Tab") {
      e.preventDefault();
      commitEdit();
      if (editing === "description") startEdit("quantity");
      else if (editing === "quantity") startEdit("unitCost");
      else if (editing === "unitCost") cancelEdit();
    }
  };

  const isModified = item.source === "adjusted";
  const validationStatus = item.validationStatus;
  const validationIssues = item.validationIssues ?? [];
  const hasValidationErrors = validationStatus === "error";
  const hasValidationWarnings = validationStatus === "warning";
  const needsReview = item.confidence < 0.9 || item.needsReview || item.syntheticAudit || hasValidationErrors || hasValidationWarnings;

  // Row background by validation status
  const rowBg = hasValidationErrors
    ? dark ? "bg-red-950/40 border-l-2 border-red-500" : "bg-red-50 border-l-2 border-red-400"
    : hasValidationWarnings
    ? dark ? "bg-amber-950/30 border-l-2 border-amber-500" : "bg-amber-50 border-l-2 border-amber-400"
    : isModified
    ? dark ? "bg-orange-950/20" : "bg-orange-50/40"
    : rowStriped
    ? dark ? "bg-white/[0.03]" : "bg-gray-50"
    : "";

  const hoverBg = selected
    ? dark ? "bg-blue-900/30 ring-1 ring-blue-500" : "bg-blue-100 ring-1 ring-blue-400"
    : dark ? "hover:bg-white/5" : "hover:bg-gray-50";

  const renderCell = (field: "description" | "quantity" | "unitCost", displayValue: string, align: string = "left") => {
    if (editing === field) {
      return (
        <input
          ref={inputRef}
          type={field === "description" ? "text" : "number"}
          step={field === "unitCost" ? "0.01" : "1"}
          min="0"
          value={editValue}
          onChange={(e) => setEditValue(e.target.value)}
          onBlur={commitEdit}
          onKeyDown={handleKeyDown}
          className={`w-full border-2 border-blue-400 rounded px-2 py-1 text-sm focus:outline-none focus:ring-2 focus:ring-blue-300 text-${align} ${dark ? "bg-slate-800 text-white" : ""}`}
        />
      );
    }
    return (
      <span
        onClick={() => startEdit(field)}
        className={`cursor-pointer px-2 py-1 rounded transition-colors inline-block w-full text-${align} ${
          isModified && field !== "description" ? "text-orange-500 font-semibold" : dark ? "text-slate-200" : "text-gray-900"
        } ${isLocked ? "cursor-default" : dark ? "hover:bg-white/10" : "hover:bg-blue-50"}`}
        title={isLocked ? "Unlock to edit" : "Click to edit"}
      >
        {displayValue}
      </span>
    );
  };

  const severityIcon = (sev: string) =>
    sev === "error" ? "🚫" : sev === "warning" ? "⚠️" : "ℹ️";

  const severityColor = (sev: string, d: boolean) =>
    sev === "error"
      ? d ? "text-red-400 bg-red-950/50 border-red-800" : "text-red-700 bg-red-50 border-red-200"
      : sev === "warning"
      ? d ? "text-amber-400 bg-amber-950/50 border-amber-800" : "text-amber-700 bg-amber-50 border-amber-200"
      : d ? "text-blue-400 bg-blue-950/50 border-blue-800" : "text-blue-700 bg-blue-50 border-blue-200";

  return (
    <>
      <tr
        onClick={() => onSelect?.(item.id)}
        className={`cursor-pointer transition-colors ${rowBg} ${hoverBg}`}
      >
        {/* Lock toggle */}
        <td className="px-2 py-2 text-center">
          <button
            onClick={(e) => { e.stopPropagation(); onLock(item.id); }}
            className={`text-sm transition-colors ${isLocked ? "text-green-500" : dark ? "text-slate-600 hover:text-slate-400" : "text-gray-300 hover:text-gray-500"}`}
            title={isLocked ? "Locked — click to unlock" : "Unlocked — click to lock"}
          >
            {isLocked ? "🔒" : "🔓"}
          </button>
        </td>

        {/* Description + validation badge */}
        <td className="px-4 py-3 text-sm">
          <div className="flex items-start gap-2">
            <div className="flex-1 min-w-0">
              {renderCell("description", item.description)}
              {isModified && (
                <span className="text-[10px] text-orange-400 font-medium px-1 py-0.5 bg-orange-500/10 rounded ml-1">
                  edited
                </span>
              )}
            </div>
            {validationIssues.length > 0 && (
              <button
                onClick={(e) => { e.stopPropagation(); setShowValidation((v) => !v); }}
                className={`flex-shrink-0 flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-bold border transition-all ${
                  hasValidationErrors
                    ? dark ? "text-red-400 bg-red-950/60 border-red-700 hover:bg-red-900/60" : "text-red-600 bg-red-100 border-red-300"
                    : dark ? "text-amber-400 bg-amber-950/60 border-amber-700 hover:bg-amber-900/60" : "text-amber-600 bg-amber-100 border-amber-300"
                }`}
                title="Click to see validation details"
              >
                {hasValidationErrors ? "🚫" : "⚠️"}
                {validationIssues.length} issue{validationIssues.length > 1 ? "s" : ""}
                <span className="text-[9px] opacity-60">{showValidation ? "▲" : "▼"}</span>
              </button>
            )}
          </div>
        </td>

        {/* Quantity */}
        <td className="px-4 py-3 text-sm text-right">
          {renderCell("quantity", item.quantity.toLocaleString(), "right")}
        </td>

        {/* Unit */}
        <td className={`px-4 py-3 text-sm ${dark ? "text-slate-400" : "text-gray-600"}`}>
          {item.unit}
        </td>

        {/* Unit Cost */}
        <td className="px-4 py-3 text-sm text-right">
          {isContractorMode ? (
            <div className="flex flex-col items-end">
              {renderCell("unitCost", `$${item.unitCost.toFixed(2)}`, "right")}
              {markupDistributed && item.baseUnitCost !== undefined && (
                <span className="text-[10px] text-blue-400 font-mono">
                  Base: ${item.baseUnitCost.toFixed(2)}
                </span>
              )}
            </div>
          ) : (
            renderCell("unitCost", `$${item.unitCost.toFixed(2)}`, "right")
          )}
        </td>

        {/* Total */}
        <td className="px-4 py-3 text-sm text-right font-medium">
          <div className="flex flex-col items-end">
            <span className={dark ? "text-slate-200" : ""}>
              ${item.totalCost.toLocaleString(undefined, { minimumFractionDigits: 0, maximumFractionDigits: 0 })}
            </span>
            {isContractorMode && markupDistributed && item.baseTotalCost !== undefined && (
              <span className="text-[10px] text-blue-400 font-mono">
                Base: ${item.baseTotalCost.toLocaleString(undefined, { maximumFractionDigits: 0 })}
              </span>
            )}
          </div>
        </td>

        {/* Confidence */}
        <td className="px-4 py-3 text-center">
          <ConfidenceBadge confidence={item.confidence} dark={dark} />
          {item.reviewReason && !item.validationIssues?.length && (
            <p className="text-[11px] text-red-400 mt-1 max-w-[120px]">{item.reviewReason}</p>
          )}
        </td>

        {/* Verify */}
        <td className="px-4 py-3 text-center">
          {needsReview ? (
            <div className="space-y-2">
              <input
                value={manualValue}
                onClick={(e) => e.stopPropagation()}
                onChange={(e) => onManualValueChange(item.id, e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault();
                    onApprove(item);
                  }
                }}
                placeholder="Verified value / notes"
                className={`w-40 border rounded px-2 py-1 text-xs ${dark ? "bg-slate-800 border-slate-600 text-white placeholder-slate-500" : ""}`}
              />
              <button
                onClick={(e) => { e.stopPropagation(); onApprove(item); }}
                className={`px-2 py-1 text-xs rounded ${
                  approved ? "bg-green-600 text-white" : "bg-red-600 text-white"
                }`}
              >
                {approved ? (typeof approved === "string" ? `Verified by ${approved}` : "Verified ✓") : "Verify"}
              </button>
            </div>
          ) : (
            <span className={`text-xs ${dark ? "text-slate-500" : "text-gray-400"}`}>Auto-pass</span>
          )}
        </td>
      </tr>

      {/* Validation Issues Expansion Panel */}
      {showValidation && validationIssues.length > 0 && (
        <tr className={hasValidationErrors
          ? dark ? "bg-red-950/30" : "bg-red-50"
          : dark ? "bg-amber-950/20" : "bg-amber-50"
        }>
          <td colSpan={8} className="px-6 py-3">
            <div className="space-y-3">
              <p className={`text-xs font-bold uppercase tracking-wider ${
                hasValidationErrors ? dark ? "text-red-400" : "text-red-600"
                : dark ? "text-amber-400" : "text-amber-600"
              }`}>
                {hasValidationErrors ? "🚫 Validation Errors — This item may not belong in this estimate" : "⚠️ Validation Warnings — Review before finalizing"}
              </p>
              {validationIssues.map((issue, idx) => (
                <div
                  key={idx}
                  className={`rounded-lg p-3 border text-xs ${severityColor(issue.severity, dark)}`}
                >
                  <div className="flex items-start gap-2 mb-1">
                    <span className="flex-shrink-0">{severityIcon(issue.severity)}</span>
                    <div className="flex-1">
                      <p className="font-semibold">{issue.message}</p>
                      <p className="mt-1 opacity-80">
                        <strong>Fix:</strong> {issue.suggestion}
                      </p>
                      {issue.engineeringNote && issue.engineeringNote !== issue.message && (
                        <p className="mt-1 opacity-60 italic">
                          <strong>Engineering note:</strong> {issue.engineeringNote}
                        </p>
                      )}
                      <p className="mt-1 opacity-40 font-mono text-[10px]">Code: {issue.code}</p>
                    </div>
                  </div>
                </div>
              ))}
              <div className="flex gap-2 pt-1">
                <button
                  onClick={(e) => { e.stopPropagation(); onApprove(item); }}
                  className={`px-3 py-1 text-xs rounded font-medium transition-all ${
                    approved
                      ? "bg-green-600 text-white"
                      : hasValidationErrors
                      ? dark ? "bg-red-800 text-red-200 hover:bg-red-700" : "bg-red-100 text-red-700 hover:bg-red-200"
                      : dark ? "bg-amber-800 text-amber-200 hover:bg-amber-700" : "bg-amber-100 text-amber-700 hover:bg-amber-200"
                  }`}
                >
                  {approved ? "✓ Override accepted" : "Override — keep this item anyway"}
                </button>
                <button
                  onClick={(e) => { e.stopPropagation(); setShowValidation(false); }}
                  className={`px-3 py-1 text-xs rounded font-medium ${dark ? "text-slate-400 hover:text-slate-300" : "text-gray-500 hover:text-gray-700"}`}
                >
                  Dismiss
                </button>
              </div>
            </div>
          </td>
        </tr>
      )}
    </>
  );
}

function ConfidenceBadge({ confidence, dark = false }: { confidence: number; dark?: boolean }) {
  const percentage = Math.round(confidence * 100);
  let dotClass = dark ? "bg-red-400" : "bg-red-500";

  if (percentage >= 90) {
    dotClass = dark ? "bg-green-400" : "bg-green-500";
  } else if (percentage >= 70) {
    dotClass = dark ? "bg-yellow-300" : "bg-yellow-500";
  }

  return (
    <span className="inline-flex items-center justify-center">
      <span className={`inline-block h-2.5 w-2.5 rounded-full ${dotClass}`} title={`Confidence ${percentage}%`} />
    </span>
  );
}
