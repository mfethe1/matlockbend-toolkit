import { useState } from "react";
import type { Estimate } from "@/types/estimate";

export function ChangeOrdersPanel({ estimate, onUpdateEstimate }: { estimate: Estimate, onUpdateEstimate: (updates: Partial<Estimate>) => void }) {
  const [orders, setOrders] = useState<any[]>(estimate.changeOrders || []);
  const [newOrder, setNewOrder] = useState({ title: "", amount: "", status: "Pending" });

  const handleAdd = () => {
    if (!newOrder.title || !newOrder.amount) return;
    const added = [...orders, { id: Date.now().toString(), ...newOrder, amount: parseFloat(newOrder.amount) }];
    setOrders(added);
    onUpdateEstimate({ changeOrders: added });
    setNewOrder({ title: "", amount: "", status: "Pending" });
  };

  return (
    <div className="bg-slate-900 border border-white/5 rounded-2xl overflow-hidden mb-8 p-8">
      <h2 className="text-2xl font-bold text-white mb-6">Change Orders (EST-WF-06)</h2>
      <div className="mb-6 flex gap-4">
        <input 
          className="bg-slate-950 border border-white/10 px-4 py-2 rounded text-white" 
          placeholder="Change Description" 
          value={newOrder.title} 
          onChange={e => setNewOrder(prev => ({...prev, title: e.target.value}))} 
        />
        <input 
          className="bg-slate-950 border border-white/10 px-4 py-2 rounded text-white" 
          placeholder="Amount ($)" 
          type="number"
          value={newOrder.amount} 
          onChange={e => setNewOrder(prev => ({...prev, amount: e.target.value}))} 
        />
        <button 
          onClick={handleAdd} 
          className="bg-blue-600 px-4 py-2 rounded font-bold text-white hover:bg-blue-700"
        >
          Add Change Order
        </button>
      </div>
      <table className="w-full text-left text-slate-300">
        <thead>
          <tr className="border-b border-white/10">
            <th className="pb-2">Description</th>
            <th className="pb-2">Amount</th>
            <th className="pb-2">Status</th>
          </tr>
        </thead>
        <tbody>
          {orders.length === 0 ? (
            <tr><td colSpan={3} className="py-4 text-center text-slate-500">No change orders yet.</td></tr>
          ) : (
            orders.map(order => (
              <tr key={order.id} className="border-b border-white/5">
                <td className="py-3">{order.title}</td>
                <td className="py-3 font-mono">${order.amount.toLocaleString()}</td>
                <td className="py-3">
                  <span className={`px-2 py-1 rounded text-xs ${order.status === 'Approved' ? 'bg-green-500/20 text-green-400' : 'bg-yellow-500/20 text-yellow-400'}`}>
                    {order.status}
                  </span>
                </td>
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}
