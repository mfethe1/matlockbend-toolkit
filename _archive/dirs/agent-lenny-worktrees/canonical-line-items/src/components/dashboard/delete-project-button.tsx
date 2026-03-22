"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

export function DeleteProjectButton({ estimateId, isSample }: { estimateId: string; isSample?: boolean }) {
  const router = useRouter();
  const [isDeleting, setIsDeleting] = useState(false);

  const onDelete = async () => {
    const label = isSample ? "Delete this getting-started example project?" : "Delete this project?";
    if (!window.confirm(label)) return;

    setIsDeleting(true);
    try {
      const response = await fetch(`/api/estimate/${estimateId}`, { method: "DELETE" });
      if (!response.ok) {
        throw new Error("Delete failed");
      }
      router.refresh();
    } catch {
      window.alert("Could not delete project. Please try again.");
    } finally {
      setIsDeleting(false);
    }
  };

  return (
    <button
      type="button"
      onClick={onDelete}
      disabled={isDeleting}
      className="inline-flex min-h-11 items-center justify-center rounded-md border border-red-500/30 px-3 py-2 text-xs font-bold text-red-400 hover:bg-red-500/10 disabled:opacity-60"
      aria-label={isSample ? "Delete getting started example" : "Delete project"}
    >
      {isDeleting ? "Deleting..." : isSample ? "Delete example" : "Delete"}
    </button>
  );
}
