"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import type { LineItem } from "@/types/estimate";

interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  timestamp: Date;
  actions?: LineItemAction[];
}

interface LineItemAction {
  type: "update" | "add" | "remove" | "flag";
  itemId?: string;
  description: string;
  changes?: Partial<LineItem>;
  applied?: boolean;
}

interface EstimateChatPanelProps {
  lineItems: LineItem[];
  projectName: string;
  estimateId?: string;
  onUpdateItem: (id: string, updates: Partial<LineItem>) => void;
  onAddItem: (item: Omit<LineItem, "id">) => void;
  onRemoveItem: (id: string) => void;
  onBulkUpdate?: (lineItems: LineItem[]) => void;
  isOpen: boolean;
  onToggle: () => void;
}

// Natural language command parser
function parseCommand(
  input: string,
  lineItems: LineItem[]
): LineItemAction[] {
  const actions: LineItemAction[] = [];
  const lower = input.toLowerCase().trim();

  // "reduce X by Y%"
  const reduceMatch = lower.match(/reduce\s+(.+?)\s+by\s+(\d+(?:\.\d+)?)\s*%/);
  if (reduceMatch) {
    const target = reduceMatch[1];
    const pct = parseFloat(reduceMatch[2]) / 100;
    const matching = lineItems.filter(
      (li) =>
        li.description.toLowerCase().includes(target) ||
        li.category.toLowerCase().includes(target)
    );
    for (const item of matching) {
      const newUnitCost = Math.round(item.unitCost * (1 - pct) * 100) / 100;
      actions.push({
        type: "update",
        itemId: item.id,
        description: `Reduce "${item.description}" unit cost by ${reduceMatch[2]}% ($${item.unitCost.toFixed(2)} → $${newUnitCost.toFixed(2)})`,
        changes: {
          unitCost: newUnitCost,
          totalCost: Math.round(item.quantity * newUnitCost * 100) / 100,
          source: "adjusted",
        },
      });
    }
    if (matching.length === 0) {
      actions.push({
        type: "flag",
        description: `No line items matching "${target}" found.`,
      });
    }
    return actions;
  }

  // "increase X by Y%"
  const increaseMatch = lower.match(/increase\s+(.+?)\s+by\s+(\d+(?:\.\d+)?)\s*%/);
  if (increaseMatch) {
    const target = increaseMatch[1];
    const pct = parseFloat(increaseMatch[2]) / 100;
    const matching = lineItems.filter(
      (li) =>
        li.description.toLowerCase().includes(target) ||
        li.category.toLowerCase().includes(target)
    );
    for (const item of matching) {
      const newUnitCost = Math.round(item.unitCost * (1 + pct) * 100) / 100;
      actions.push({
        type: "update",
        itemId: item.id,
        description: `Increase "${item.description}" unit cost by ${increaseMatch[2]}% ($${item.unitCost.toFixed(2)} → $${newUnitCost.toFixed(2)})`,
        changes: {
          unitCost: newUnitCost,
          totalCost: Math.round(item.quantity * newUnitCost * 100) / 100,
          source: "adjusted",
        },
      });
    }
    if (matching.length === 0) {
      actions.push({
        type: "flag",
        description: `No line items matching "${target}" found.`,
      });
    }
    return actions;
  }

  // "set X quantity to Y"
  const setQtyMatch = lower.match(/set\s+(.+?)\s+quantity\s+to\s+(\d+(?:\.\d+)?)/);
  if (setQtyMatch) {
    const target = setQtyMatch[1];
    const newQty = parseFloat(setQtyMatch[2]);
    const matching = lineItems.filter(
      (li) =>
        li.description.toLowerCase().includes(target) ||
        li.category.toLowerCase().includes(target)
    );
    for (const item of matching) {
      actions.push({
        type: "update",
        itemId: item.id,
        description: `Set "${item.description}" quantity to ${newQty} (was ${item.quantity})`,
        changes: {
          quantity: newQty,
          totalCost: Math.round(newQty * item.unitCost * 100) / 100,
          source: "adjusted",
        },
      });
    }
    return actions;
  }

  // "set X unit cost to $Y"
  const setUCMatch = lower.match(/set\s+(.+?)\s+(?:unit\s*cost|price)\s+to\s+\$?(\d+(?:\.\d+)?)/);
  if (setUCMatch) {
    const target = setUCMatch[1];
    const newUC = parseFloat(setUCMatch[2]);
    const matching = lineItems.filter(
      (li) =>
        li.description.toLowerCase().includes(target) ||
        li.category.toLowerCase().includes(target)
    );
    for (const item of matching) {
      actions.push({
        type: "update",
        itemId: item.id,
        description: `Set "${item.description}" unit cost to $${newUC.toFixed(2)} (was $${item.unitCost.toFixed(2)})`,
        changes: {
          unitCost: newUC,
          totalCost: Math.round(item.quantity * newUC * 100) / 100,
          source: "adjusted",
        },
      });
    }
    return actions;
  }

  // "swap X for Y" — rename description
  const swapMatch = lower.match(/swap\s+(.+?)\s+(?:for|with|to)\s+(.+)/);
  if (swapMatch) {
    const from = swapMatch[1];
    const to = swapMatch[2];
    const matching = lineItems.filter((li) =>
      li.description.toLowerCase().includes(from)
    );
    for (const item of matching) {
      const newDesc = item.description.replace(new RegExp(from, "gi"), to);
      actions.push({
        type: "update",
        itemId: item.id,
        description: `Swap "${item.description}" → "${newDesc}"`,
        changes: {
          description: newDesc,
          source: "adjusted",
        },
      });
    }
    return actions;
  }

  // "remove X"
  const removeMatch = lower.match(/remove\s+(.+)/);
  if (removeMatch) {
    const target = removeMatch[1];
    const matching = lineItems.filter(
      (li) =>
        li.description.toLowerCase().includes(target) ||
        li.category.toLowerCase().includes(target)
    );
    for (const item of matching) {
      actions.push({
        type: "remove",
        itemId: item.id,
        description: `Remove "${item.description}" ($${item.totalCost.toLocaleString()})`,
      });
    }
    return actions;
  }

  // "what's the confidence on X" / "show confidence for X"
  const confMatch = lower.match(/(?:confidence|accuracy|quality)\s+(?:on|for|of)\s+(.+)/);
  if (confMatch) {
    const target = confMatch[1];
    const matching = lineItems.filter(
      (li) =>
        li.description.toLowerCase().includes(target) ||
        li.category.toLowerCase().includes(target)
    );
    for (const item of matching) {
      const pct = Math.round(item.confidence * 100);
      const status = pct >= 90 ? "🟢 High" : pct >= 70 ? "🟡 Medium" : "🔴 Low";
      actions.push({
        type: "flag",
        itemId: item.id,
        description: `"${item.description}": ${status} (${pct}%)${item.reviewReason ? ` — ${item.reviewReason}` : ""}`,
      });
    }
    if (matching.length === 0) {
      actions.push({
        type: "flag",
        description: `No items matching "${target}" found.`,
      });
    }
    return actions;
  }

  // "summary" / "total" / "overview"
  if (lower.match(/^(summary|total|overview|show totals|totals)$/)) {
    const catTotals: Record<string, number> = {};
    let grandTotal = 0;
    for (const item of lineItems) {
      catTotals[item.category] = (catTotals[item.category] || 0) + item.totalCost;
      grandTotal += item.totalCost;
    }
    const lines = Object.entries(catTotals)
      .sort(([, a], [, b]) => b - a)
      .map(([cat, total]) => `• ${cat}: $${total.toLocaleString()} (${((total / grandTotal) * 100).toFixed(1)}%)`)
      .join("\n");
    actions.push({
      type: "flag",
      description: `📊 Category Breakdown:\n${lines}\n\n💰 Grand Total: $${grandTotal.toLocaleString()}`,
    });
    return actions;
  }

  // Fallback
  actions.push({
    type: "flag",
    description: `I understand commands like:\n• "reduce concrete by 10%"\n• "increase manholes by 5%"\n• "set dewatering unit cost to $50000"\n• "swap PVC for DIP"\n• "remove traffic control"\n• "confidence on manholes"\n• "summary"`,
  });
  return actions;
}

export function EstimateChatPanel({
  lineItems,
  projectName,
  estimateId,
  onUpdateItem,
  onAddItem,
  onRemoveItem,
  onBulkUpdate,
  isOpen,
  onToggle,
}: EstimateChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "system",
      content: `👋 I'm your BuildBid estimating assistant for "${projectName}". I can:\n\n• Search pricing databases\n• Update/add/remove line items\n• Validate against market rates\n• Run scope gap analysis\n• Bulk-adjust categories\n\nTry: "validate this estimate" or "reduce concrete by 10%"`,
      timestamp: new Date(),
    },
  ]);
  const [inputText, setInputText] = useState("");
  const [pendingActions, setPendingActions] = useState<LineItemAction[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  useEffect(() => {
    if (isOpen) inputRef.current?.focus();
  }, [isOpen]);

  const handleSend = async () => {
    const text = inputText.trim();
    if (!text || isLoading) return;

    const userMsg: ChatMessage = {
      id: Date.now().toString(),
      role: "user",
      content: text,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMsg]);
    setInputText("");
    setIsLoading(true);

    // Try the server-side agent API first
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

      if (res.ok) {
        const data = await res.json();

        const assistantMsg: ChatMessage = {
          id: (Date.now() + 1).toString(),
          role: "assistant",
          content: data.reply || "Done.",
          timestamp: new Date(),
        };

        setMessages((prev) => [...prev, assistantMsg]);

        // If the agent updated the estimate, push changes to the UI
        if (data.updatedEstimate?.lineItems && onBulkUpdate) {
          onBulkUpdate(data.updatedEstimate.lineItems);
          setMessages((prev) => [
            ...prev,
            {
              id: (Date.now() + 2).toString(),
              role: "system",
              content: `✅ Estimate updated. New total: $${(data.updatedEstimate.totalCost || data.updatedEstimate.subtotal || 0).toLocaleString()}`,
              timestamp: new Date(),
            },
          ]);
        }

        setIsLoading(false);
        return;
      }
    } catch {
      // API unavailable — fall back to local parsing
    }

    // Fallback: local command parsing
    const actions = parseCommand(text, lineItems);
    const hasRealActions = actions.some((a) => a.type !== "flag");

    const assistantMsg: ChatMessage = {
      id: (Date.now() + 1).toString(),
      role: "assistant",
      content: hasRealActions
        ? `Found ${actions.filter((a) => a.type !== "flag").length} changes to apply:`
        : actions.map((a) => a.description).join("\n\n"),
      timestamp: new Date(),
      actions: hasRealActions ? actions : undefined,
    };

    setMessages((prev) => [...prev, assistantMsg]);
    setIsLoading(false);

    if (hasRealActions) {
      setPendingActions(actions.filter((a) => a.type !== "flag"));
    }
  };

  const applyAction = (action: LineItemAction) => {
    if (action.type === "update" && action.itemId && action.changes) {
      onUpdateItem(action.itemId, action.changes);
    } else if (action.type === "remove" && action.itemId) {
      onRemoveItem(action.itemId);
    }
    action.applied = true;
    setPendingActions((prev) => [...prev]);

    setMessages((prev) => [
      ...prev,
      {
        id: Date.now().toString(),
        role: "system",
        content: `✅ Applied: ${action.description}`,
        timestamp: new Date(),
      },
    ]);
  };

  const applyAllPending = () => {
    for (const action of pendingActions) {
      if (!action.applied) {
        if (action.type === "update" && action.itemId && action.changes) {
          onUpdateItem(action.itemId, action.changes);
        } else if (action.type === "remove" && action.itemId) {
          onRemoveItem(action.itemId);
        }
        action.applied = true;
      }
    }
    setPendingActions([]);
    setMessages((prev) => [
      ...prev,
      {
        id: Date.now().toString(),
        role: "system",
        content: `✅ All changes applied successfully.`,
        timestamp: new Date(),
      },
    ]);
  };

  if (!isOpen) {
    return (
      <button
        onClick={onToggle}
        className="fixed bottom-6 right-6 w-14 h-14 bg-blue-600 text-white rounded-full shadow-lg hover:bg-blue-700 transition-all hover:scale-105 flex items-center justify-center text-xl z-50"
        title="Open BidCraft Assistant"
      >
        💬
      </button>
    );
  }

  return (
    <div className="fixed bottom-0 right-0 w-full sm:w-[420px] h-[600px] bg-white border-l border-t border-gray-200 shadow-2xl rounded-tl-xl z-50 flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-gray-200 bg-gradient-to-r from-blue-600 to-blue-700 rounded-tl-xl">
        <div className="flex items-center gap-2">
          <span className="text-lg">🤖</span>
          <div>
            <h3 className="text-white font-semibold text-sm">BidCraft Assistant</h3>
            <p className="text-blue-200 text-xs">{lineItems.length} line items · {projectName}</p>
          </div>
        </div>
        <button
          onClick={onToggle}
          className="text-white/80 hover:text-white text-xl transition-colors"
        >
          ✕
        </button>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-3 space-y-3">
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-[85%] rounded-lg px-3 py-2 text-sm ${
                msg.role === "user"
                  ? "bg-blue-600 text-white"
                  : msg.role === "system"
                  ? "bg-green-50 text-green-800 border border-green-200"
                  : "bg-gray-100 text-gray-800"
              }`}
            >
              <p className="whitespace-pre-wrap">{msg.content}</p>
              {msg.actions && (
                <div className="mt-2 space-y-2">
                  {msg.actions
                    .filter((a) => a.type !== "flag")
                    .map((action, i) => (
                      <div
                        key={i}
                        className="flex items-start gap-2 bg-white/80 rounded p-2 text-xs"
                      >
                        <div className="flex-1">
                          <p className="text-gray-700">{action.description}</p>
                        </div>
                        <button
                          onClick={() => applyAction(action)}
                          disabled={action.applied}
                          className={`px-2 py-1 rounded text-xs font-medium whitespace-nowrap ${
                            action.applied
                              ? "bg-green-100 text-green-700"
                              : "bg-blue-500 text-white hover:bg-blue-600"
                          }`}
                        >
                          {action.applied ? "Applied ✓" : "Apply"}
                        </button>
                      </div>
                    ))}
                  {msg.actions.filter((a) => a.type !== "flag" && !a.applied).length > 1 && (
                    <button
                      onClick={applyAllPending}
                      className="w-full py-1.5 bg-blue-600 text-white rounded text-xs font-medium hover:bg-blue-700"
                    >
                      Apply All Changes
                    </button>
                  )}
                </div>
              )}
            </div>
          </div>
        ))}
        <div ref={messagesEndRef} />
        {isLoading && (
          <div className="flex justify-start">
            <div className="bg-gray-100 rounded-lg px-3 py-2 text-sm text-gray-500 flex items-center gap-2">
              <div className="flex gap-1">
                <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: "0ms" }} />
                <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: "150ms" }} />
                <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: "300ms" }} />
              </div>
              Analyzing...
            </div>
          </div>
        )}
      </div>

      {/* Input */}
      <div className="border-t border-gray-200 px-4 py-3">
        <div className="flex gap-2">
          <input
            ref={inputRef}
            type="text"
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && !isLoading && handleSend()}
            placeholder={isLoading ? "Agent is thinking..." : 'Try "validate this estimate"...'}
            disabled={isLoading}
            className="flex-1 border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-300 focus:border-blue-400"
          />
          <button
            onClick={handleSend}
            disabled={!inputText.trim() || isLoading}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors"
          >
            Send
          </button>
        </div>
      </div>
    </div>
  );
}
