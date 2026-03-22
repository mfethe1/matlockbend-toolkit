"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import type { LineItem } from "@/types/estimate";

// ─── Types ───

interface ToolCall {
  tool: string;
  input: Record<string, unknown>;
  result: string;
}

interface AgentChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  timestamp: Date;
  toolCalls?: ToolCall[];
  creditsUsed?: number;
  mutationsApplied?: boolean;
}

interface AgentPanelProps {
  lineItems: LineItem[];
  projectName: string;
  estimateId?: string;
  onBulkUpdate?: (lineItems: LineItem[]) => void;
  onUpdateItem: (id: string, updates: Partial<LineItem>) => void;
  onAddItem: (item: Omit<LineItem, "id">) => void;
  onRemoveItem: (id: string) => void;
  isOpen: boolean;
  onToggle: () => void;
}

// Tool name → friendly label + emoji
const TOOL_LABELS: Record<string, { label: string; emoji: string }> = {
  edit_line_item: { label: "Editing line item", emoji: "✏️" },
  add_line_item: { label: "Adding line item", emoji: "➕" },
  remove_line_item: { label: "Removing line item", emoji: "🗑️" },
  search_cost_database: { label: "Searching cost DB", emoji: "🔍" },
  validate_estimate: { label: "Validating estimate", emoji: "✅" },
  apply_markup: { label: "Applying markup", emoji: "💰" },
  apply_regional_pricing: { label: "Regional pricing", emoji: "📍" },
  generate_rfi: { label: "Generating RFI", emoji: "📋" },
  scan_for_nic: { label: "Scanning NIC/exclusions", emoji: "🔎" },
  compare_historical: { label: "Comparing historical", emoji: "📊" },
  save_estimate: { label: "Saving estimate", emoji: "💾" },
  get_estimate: { label: "Loading estimate", emoji: "📂" },
  update_line_item: { label: "Updating line item", emoji: "✏️" },
  lookup_cost: { label: "Looking up cost", emoji: "💲" },
  get_regional_multiplier: { label: "Regional multiplier", emoji: "📍" },
};

function getToolInfo(name: string) {
  return TOOL_LABELS[name] || { label: name, emoji: "🔧" };
}

// ─── Tool Call Display ───

function ToolCallBadge({ call }: { call: ToolCall }) {
  const [expanded, setExpanded] = useState(false);
  const info = getToolInfo(call.tool);

  return (
    <div className="mt-1">
      <button
        onClick={() => setExpanded(!expanded)}
        className="inline-flex items-center gap-1 px-2 py-0.5 bg-slate-100 hover:bg-slate-200 border border-slate-200 rounded text-xs text-slate-600 transition-colors"
      >
        <span>{info.emoji}</span>
        <span className="font-medium">{info.label}</span>
        <span className="text-slate-400 ml-1">{expanded ? "▲" : "▼"}</span>
      </button>
      {expanded && (
        <div className="mt-1 ml-2 p-2 bg-slate-50 border border-slate-200 rounded text-xs font-mono">
          <div className="text-slate-500 mb-1">Input:</div>
          <pre className="whitespace-pre-wrap text-slate-700 mb-2">
            {JSON.stringify(call.input, null, 2)}
          </pre>
          <div className="text-slate-500 mb-1">Result:</div>
          <pre className="whitespace-pre-wrap text-slate-700 max-h-32 overflow-y-auto">
            {typeof call.result === "string"
              ? call.result.length > 500
                ? call.result.slice(0, 500) + "..."
                : call.result
              : JSON.stringify(call.result, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}

// ─── Thinking/Progress Indicator ───

function ThinkingIndicator({ activeTool }: { activeTool?: string }) {
  const info = activeTool ? getToolInfo(activeTool) : null;

  return (
    <div className="flex justify-start">
      <div className="bg-gray-100 rounded-lg px-3 py-2 text-sm text-gray-500 flex items-center gap-2 max-w-[85%]">
        <div className="flex gap-1">
          <span
            className="w-1.5 h-1.5 bg-blue-400 rounded-full animate-bounce"
            style={{ animationDelay: "0ms" }}
          />
          <span
            className="w-1.5 h-1.5 bg-blue-400 rounded-full animate-bounce"
            style={{ animationDelay: "150ms" }}
          />
          <span
            className="w-1.5 h-1.5 bg-blue-400 rounded-full animate-bounce"
            style={{ animationDelay: "300ms" }}
          />
        </div>
        {info ? (
          <span>
            {info.emoji} {info.label}...
          </span>
        ) : (
          <span>Thinking...</span>
        )}
      </div>
    </div>
  );
}

// ─── Quick Suggestions ───

const QUICK_SUGGESTIONS = [
  "Validate this estimate",
  "Show me a summary",
  "Flag low-confidence items",
  "Check for missing scope",
  "Compare to market rates",
];

function QuickSuggestions({ onSelect }: { onSelect: (text: string) => void }) {
  return (
    <div className="flex flex-wrap gap-1.5 px-1">
      {QUICK_SUGGESTIONS.map((s) => (
        <button
          key={s}
          onClick={() => onSelect(s)}
          className="px-2.5 py-1 bg-blue-50 hover:bg-blue-100 border border-blue-200 rounded-full text-xs text-blue-700 transition-colors"
        >
          {s}
        </button>
      ))}
    </div>
  );
}

// ─── Main Component ───

export function AgentPanel({
  lineItems,
  projectName,
  estimateId,
  onBulkUpdate,
  onUpdateItem,
  onAddItem,
  onRemoveItem,
  isOpen,
  onToggle,
}: AgentPanelProps) {
  const [messages, setMessages] = useState<AgentChatMessage[]>([
    {
      id: "welcome",
      role: "system",
      content: `👋 I'm your BuildBid AI estimator for "${projectName}". I can search pricing databases, validate your estimate, adjust line items, run scope gap analysis, and more. Ask me anything about this estimate.`,
      timestamp: new Date(),
    },
  ]);
  const [inputText, setInputText] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [showSuggestions, setShowSuggestions] = useState(true);
  const [totalCreditsUsed, setTotalCreditsUsed] = useState(0);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  useEffect(() => {
    if (isOpen) inputRef.current?.focus();
  }, [isOpen]);

  const handleSend = useCallback(
    async (overrideText?: string) => {
      const text = (overrideText || inputText).trim();
      if (!text || isLoading) return;

      setShowSuggestions(false);

      const userMsg: AgentChatMessage = {
        id: `user-${Date.now()}`,
        role: "user",
        content: text,
        timestamp: new Date(),
      };

      setMessages((prev) => [...prev, userMsg]);
      setInputText("");
      setIsLoading(true);

      try {
        const res = await fetch("/api/agent", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            estimateId,
            message: text,
            history: messages
              .filter((m) => m.role !== "system")
              .map((m) => ({ role: m.role, content: m.content })),
          }),
        });

        if (!res.ok) {
          throw new Error(`API error: ${res.status}`);
        }

        const data = await res.json();

        const assistantMsg: AgentChatMessage = {
          id: `asst-${Date.now()}`,
          role: "assistant",
          content: data.reply || "Done.",
          timestamp: new Date(),
          toolCalls: data.toolCalls || [],
          creditsUsed: data.creditsUsed || 0,
          mutationsApplied: data.mutationsApplied || false,
        };

        setMessages((prev) => [...prev, assistantMsg]);
        setTotalCreditsUsed((prev) => prev + (data.creditsUsed || 0));

        // Apply estimate mutations to the UI
        if (data.updatedEstimate?.lineItems && onBulkUpdate) {
          onBulkUpdate(data.updatedEstimate.lineItems);

          const newTotal =
            data.updatedEstimate.total ||
            data.updatedEstimate.subtotal ||
            data.updatedEstimate.lineItems.reduce(
              (sum: number, li: LineItem) => sum + (li.totalCost || 0),
              0
            );

          setMessages((prev) => [
            ...prev,
            {
              id: `sys-${Date.now()}`,
              role: "system",
              content: `✅ Estimate updated — ${data.updatedEstimate.lineItems.length} items, new total: $${newTotal.toLocaleString()}`,
              timestamp: new Date(),
            },
          ]);
        }
      } catch (err) {
        const errorMsg: AgentChatMessage = {
          id: `err-${Date.now()}`,
          role: "system",
          content: `⚠️ Agent unavailable. ${err instanceof Error ? err.message : "Try again."}`,
          timestamp: new Date(),
        };
        setMessages((prev) => [...prev, errorMsg]);
      } finally {
        setIsLoading(false);
      }
    },
    [inputText, isLoading, messages, estimateId, onBulkUpdate]
  );

  const clearHistory = useCallback(() => {
    setMessages([
      {
        id: "welcome-reset",
        role: "system",
        content: `🔄 Conversation cleared. ${lineItems.length} line items in "${projectName}".`,
        timestamp: new Date(),
      },
    ]);
    setShowSuggestions(true);
    setTotalCreditsUsed(0);
  }, [lineItems.length, projectName]);

  // ─── Collapsed state (FAB) ───

  if (!isOpen) {
    return (
      <button
        onClick={onToggle}
        className="fixed bottom-6 right-6 w-14 h-14 bg-blue-600 text-white rounded-full shadow-lg hover:bg-blue-700 transition-all hover:scale-105 flex items-center justify-center z-50 group"
        title="Open BuildBid Agent"
      >
        <span className="text-xl">🤖</span>
        <span className="absolute -top-1 -right-1 w-3 h-3 bg-green-400 rounded-full border-2 border-white" />
      </button>
    );
  }

  // ─── Expanded panel ───

  return (
    <div className="fixed bottom-0 right-0 w-full sm:w-[440px] h-[640px] bg-white border-l border-t border-gray-200 shadow-2xl rounded-tl-xl z-50 flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-gray-100 bg-gradient-to-r from-blue-600 to-indigo-600 rounded-tl-xl">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 bg-white/20 rounded-lg flex items-center justify-center">
            <span className="text-base">🤖</span>
          </div>
          <div>
            <h3 className="text-white font-semibold text-sm leading-tight">
              BuildBid Agent
            </h3>
            <p className="text-blue-200 text-[11px]">
              {lineItems.length} items · {projectName}
              {totalCreditsUsed > 0 && ` · ${totalCreditsUsed} credits`}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-1">
          <button
            onClick={clearHistory}
            className="text-white/60 hover:text-white p-1 transition-colors"
            title="Clear conversation"
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
              />
            </svg>
          </button>
          <button
            onClick={onToggle}
            className="text-white/60 hover:text-white p-1 text-lg transition-colors"
          >
            ✕
          </button>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-3 space-y-3">
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-[88%] rounded-xl px-3.5 py-2.5 text-sm leading-relaxed ${
                msg.role === "user"
                  ? "bg-blue-600 text-white rounded-br-sm"
                  : msg.role === "system"
                  ? "bg-emerald-50 text-emerald-800 border border-emerald-200 rounded-bl-sm"
                  : "bg-gray-50 text-gray-800 border border-gray-200 rounded-bl-sm"
              }`}
            >
              <p className="whitespace-pre-wrap">{msg.content}</p>

              {/* Tool calls (collapsible) */}
              {msg.toolCalls && msg.toolCalls.length > 0 && (
                <div className="mt-2 pt-2 border-t border-gray-200/60 space-y-1">
                  <div className="text-[11px] text-slate-400 font-medium uppercase tracking-wide">
                    {msg.toolCalls.length} tool call{msg.toolCalls.length > 1 ? "s" : ""}
                  </div>
                  {msg.toolCalls.map((tc, i) => (
                    <ToolCallBadge key={i} call={tc} />
                  ))}
                </div>
              )}

              {/* Mutation badge */}
              {msg.mutationsApplied && (
                <div className="mt-2 inline-flex items-center gap-1 px-2 py-0.5 bg-emerald-100 text-emerald-700 rounded text-[11px] font-medium">
                  ✅ Estimate updated
                </div>
              )}
            </div>
          </div>
        ))}

        {/* Loading state */}
        {isLoading && <ThinkingIndicator />}

        <div ref={messagesEndRef} />

        {/* Quick suggestions on first view */}
        {showSuggestions && messages.length <= 1 && (
          <div className="pt-2">
            <p className="text-xs text-gray-400 mb-2 px-1">Quick actions:</p>
            <QuickSuggestions onSelect={(text) => handleSend(text)} />
          </div>
        )}
      </div>

      {/* Input */}
      <div className="border-t border-gray-200 px-4 py-3 bg-gray-50/50">
        <div className="flex gap-2">
          <input
            ref={inputRef}
            type="text"
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey && !isLoading) {
                e.preventDefault();
                handleSend();
              }
            }}
            placeholder={
              isLoading
                ? "Agent is working..."
                : 'Try "reduce concrete by 10%" or "validate estimate"'
            }
            disabled={isLoading}
            className="flex-1 border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-300 focus:border-blue-400 disabled:bg-gray-100 disabled:text-gray-400 bg-white"
          />
          <button
            onClick={() => handleSend()}
            disabled={!inputText.trim() || isLoading}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors"
          >
            {isLoading ? (
              <svg className="w-4 h-4 animate-spin" viewBox="0 0 24 24">
                <circle
                  className="opacity-25"
                  cx="12"
                  cy="12"
                  r="10"
                  stroke="currentColor"
                  strokeWidth="4"
                  fill="none"
                />
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                />
              </svg>
            ) : (
              "Send"
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
