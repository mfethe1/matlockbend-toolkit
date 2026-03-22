"use client";

import { useState } from "react";

type IntegrationStatus = {
  healthy: boolean;
  details?: string;
  tokenExpiresAt?: string | null;
  lastSyncAt?: string | null;
};

type IntegrationCardProps = {
  provider: string;
  name: string;
  description: string;
  status?: IntegrationStatus;
};

export function IntegrationCard({ provider, name, description, status }: IntegrationCardProps) {
  const [busy, setBusy] = useState<null | "connect" | "sync" | "disconnect">(null);
  const [message, setMessage] = useState<string | null>(null);

  const isConnected = Boolean(status?.details && status.details !== "Not connected");

  const handleConnect = async () => {
    setBusy("connect");
    setMessage(null);
    try {
      const res = await fetch(`/api/integrations/${provider}/connect`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.error ?? "Unable to start OAuth");
      window.location.href = data.authorizationUrl;
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setBusy(null);
    }
  };

  const handleSync = async () => {
    setBusy("sync");
    setMessage(null);
    try {
      const res = await fetch(`/api/integrations/${provider}/sync`, { method: "POST" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error ?? "Sync failed");
      setMessage("Sync completed.");
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setBusy(null);
    }
  };

  const handleDisconnect = async () => {
    setBusy("disconnect");
    setMessage(null);
    try {
      const res = await fetch(`/api/integrations/${provider}/status`, { method: "DELETE" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error ?? "Disconnect failed");
      setMessage("Disconnected.");
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setBusy(null);
    }
  };

  return (
    <article className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
      <div className="mb-4 flex items-start justify-between">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">{name}</h3>
          <p className="mt-1 text-sm text-gray-600">{description}</p>
        </div>
        <span
          className={`rounded-full px-2 py-1 text-xs font-medium ${
            isConnected ? "bg-emerald-100 text-emerald-700" : "bg-gray-100 text-gray-600"
          }`}
        >
          {isConnected ? "Connected" : "Not connected"}
        </span>
      </div>

      <dl className="space-y-1 text-sm">
        <div className="flex justify-between gap-2">
          <dt className="text-gray-500">Health</dt>
          <dd className="text-gray-800">{status?.details ?? "No status available"}</dd>
        </div>
        <div className="flex justify-between gap-2">
          <dt className="text-gray-500">Last sync</dt>
          <dd className="text-gray-800">{status?.lastSyncAt ? new Date(status.lastSyncAt).toLocaleString() : "Never"}</dd>
        </div>
      </dl>

      <div className="mt-4 flex flex-wrap gap-2">
        <button
          type="button"
          onClick={handleConnect}
          disabled={busy !== null}
          className="rounded-md bg-blue-600 px-3 py-2 text-sm font-medium text-white disabled:opacity-50"
        >
          {busy === "connect" ? "Connecting..." : isConnected ? "Reconnect" : "Connect"}
        </button>
        <button
          type="button"
          onClick={handleSync}
          disabled={busy !== null || !isConnected}
          className="rounded-md border border-gray-300 bg-white px-3 py-2 text-sm font-medium text-gray-800 disabled:opacity-50"
        >
          {busy === "sync" ? "Syncing..." : "Sync now"}
        </button>
        <button
          type="button"
          onClick={handleDisconnect}
          disabled={busy !== null || !isConnected}
          className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm font-medium text-red-700 disabled:opacity-50"
        >
          {busy === "disconnect" ? "Disconnecting..." : "Disconnect"}
        </button>
      </div>

      {message ? <p className="mt-3 text-xs text-gray-600">{message}</p> : null}
    </article>
  );
}
