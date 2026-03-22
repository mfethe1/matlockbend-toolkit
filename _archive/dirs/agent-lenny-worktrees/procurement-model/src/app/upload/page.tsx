"use client";

import { useState, useRef, useCallback } from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { LARGE_FILE_THRESHOLD_BYTES, MAX_DIRECT_UPLOAD_BYTES } from "@/lib/upload-policy";
import { readUploadApiResponseSafe, toActionableUploadError } from "@/lib/upload-api-response";

export default function UploadPage() {
  const router = useRouter();
  const [isDragging, setIsDragging] = useState(false);
  const [files, setFiles] = useState<File[]>([]);
  const [uploading, setUploading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [uploadProgress, setUploadProgress] = useState<string>("");
  const [projectName, setProjectName] = useState<string>("");
  const fileInputRef = useRef<HTMLInputElement>(null);


  const validTypes = [
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/gif",
    "image/webp",
    "image/heic",
    "image/heif",
    "application/pdf",
    "image/vnd.dwg",
    "application/acad",
    "application/dxf",
  ];

  const validateIncomingFiles = (incoming: File[]) => {
    const accepted: File[] = [];

    for (const selectedFile of incoming) {
      const isDwgByName = /\.(dwg|dxf)$/i.test(selectedFile.name);
      const isImageByName = /\.(jpg|jpeg|png|gif|webp|heic|heif)$/i.test(selectedFile.name);
      const typeAllowed = validTypes.includes(selectedFile.type) || isDwgByName || isImageByName;

      if (!typeAllowed) {
        setError("Some files were skipped. Supported: JPG, PNG, GIF, WEBP, PDF, DWG, DXF");
        continue;
      }
      if (selectedFile.size > MAX_DIRECT_UPLOAD_BYTES) {
        setError("Some files were skipped. Each file must be under 500MB");
        continue;
      }
      accepted.push(selectedFile);
    }

    setFiles((prev) => {
      const merged = [...prev, ...accepted];
      return merged.slice(0, 25);
    });
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    setError(null);
    validateIncomingFiles(Array.from(e.dataTransfer.files));
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    setError(null);
    const selected = Array.from(e.target.files ?? []);
    validateIncomingFiles(selected);
  };

  /** Upload a single large file directly to R2 via presigned URL */
  const uploadDirectToR2 = useCallback(async (file: File): Promise<{ key: string; uploadId: string }> => {
    // 1. Get presigned URL from our API
    const presignRes = await fetch("/api/upload/presign", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        fileName: file.name,
        mimeType: file.type || "application/octet-stream",
        fileSize: file.size,
      }),
    });

    if (!presignRes.ok) {
      const err = await readUploadApiResponseSafe(presignRes);
      throw new Error(toActionableUploadError(err, presignRes.status));
    }

    const presignPayload = await readUploadApiResponseSafe(presignRes) as { uploadUrl?: string; key?: string; uploadId?: string } | null;
    const uploadUrl = presignPayload?.uploadUrl;
    const key = presignPayload?.key;
    const uploadId = presignPayload?.uploadId;
    if (!uploadUrl || !key || !uploadId) {
      throw new Error("Failed to get upload URL.");
    }

    // 2. Upload directly to R2
    setUploadProgress(`Uploading ${file.name} (${(file.size / 1024 / 1024).toFixed(0)}MB)...`);

    const uploadRes = await fetch(uploadUrl, {
      method: "PUT",
      body: file,
      headers: { "Content-Type": file.type || "application/octet-stream" },
    });

    if (!uploadRes.ok) {
      throw new Error(`Direct upload failed: HTTP ${uploadRes.status} ${uploadRes.statusText}`);
    }

    return { key, uploadId };
  }, []);

  const handleUpload = async () => {
    if (!files.length) return;

    setUploading(true);
    setError(null);
    setUploadProgress("");

    try {
      const LARGE_FILE_THRESHOLD = LARGE_FILE_THRESHOLD_BYTES;
      const MAX_UPLOAD_SIZE = MAX_DIRECT_UPLOAD_BYTES;
      const oversized = files.filter((f) => f.size > MAX_UPLOAD_SIZE);
      if (oversized.length > 0) {
        setError(`File(s) too large (max 500MB): ${oversized.map((f) => f.name).join(", ")}`);
        setUploading(false);
        return;
      }

      const serverFiles = files.filter((f) => f.size <= LARGE_FILE_THRESHOLD);
      const largeFiles = files.filter((f) => f.size > LARGE_FILE_THRESHOLD);

      const directUploads: Array<{ key: string; uploadId: string; fileName: string }> = [];
      for (const file of largeFiles) {
        try {
          setUploadProgress(`Uploading ${file.name} (${(file.size / 1024 / 1024).toFixed(0)}MB) to cloud storage...`);
          const result = await uploadDirectToR2(file);
          directUploads.push({ ...result, fileName: file.name });
        } catch (err) {
          console.warn(`R2 upload failed for ${file.name}:`, err);
          // Only fall back to server for files under 50MB — larger files will
          // exceed the serverless body parser limit and produce a confusing
          // "Unexpected end of multipart data" error.
          if (file.size <= LARGE_FILE_THRESHOLD) {
            serverFiles.push(file);
          } else {
            throw new Error(
              `Cloud upload failed for "${file.name}" (${(file.size / 1024 / 1024).toFixed(0)}MB). ` +
              `This file is too large for direct server upload. Please check your connection and retry. ` +
              `If this persists, contact support.`
            );
          }
        }
      }

      const submitForProcessing = async (
        localFiles: File[],
        cloudRefs: Array<{ key: string; uploadId: string; fileName: string }>,
      ) => {
        const formData = new FormData();
        localFiles.forEach((file) => formData.append("files", file));
        if (cloudRefs.length > 0) {
          formData.append("directUploads", JSON.stringify(cloudRefs));
        }
        if (projectName.trim()) {
          formData.append("projectName", projectName.trim());
        }

        return fetch("/api/upload", { method: "POST", body: formData });
      };

      const totalSize = serverFiles.reduce((sum, f) => sum + f.size, 0);
      if (serverFiles.length > 0) {
        setUploadProgress(`Processing ${serverFiles.length} file(s) (${(totalSize / 1024 / 1024).toFixed(0)}MB)...`);
      } else if (directUploads.length > 0) {
        setUploadProgress("Generating estimate from uploaded files...");
      }

      if (serverFiles.length === 0 && directUploads.length === 0) {
        throw new Error("No files could be uploaded. Please try again.");
      }

      let response = await submitForProcessing(serverFiles, directUploads);
      let data = await readUploadApiResponseSafe(response);

      const shouldRetryViaDirect = !response.ok
        && serverFiles.length > 0
        && (data?.code === "UPLOAD_FORMDATA_PARSE_FAILED" || data?.code === "UPLOAD_INTERNAL_ERROR");

      if (shouldRetryViaDirect) {
        setUploadProgress("Retrying via cloud upload fallback...");
        const fallbackDirectUploads = [...directUploads];

        for (const file of serverFiles) {
          const result = await uploadDirectToR2(file);
          fallbackDirectUploads.push({ ...result, fileName: file.name });
        }

        response = await submitForProcessing([], fallbackDirectUploads);
        data = await readUploadApiResponseSafe(response);
      }

      if (!response.ok || !data?.estimateId) {
        if (data?.code === "UPLOAD_UNAUTHORIZED" || response.status === 401) {
          router.push(`/login?next=${encodeURIComponent("/upload")}`);
          return;
        }
        // Redirect to billing if credits exhausted
        if (data?.code === "INSUFFICIENT_CREDITS" || response.status === 402) {
          router.push("/billing?out_of_credits=true");
          return;
        }
        throw new Error(toActionableUploadError(data, response.status));
      }

      setUploading(false);
      setAnalyzing(true);
      await new Promise((resolve) => setTimeout(resolve, 1200));
      router.push(`/estimate/${data.estimateId}`);
    } catch (err) {
      console.error("Upload error:", err);
      setError(err instanceof Error ? err.message : "Failed to upload and process files. Please check your internet and sign-in status.");
      setUploading(false);
      setAnalyzing(false);
    }
  };

  const handleReset = () => {
    setFiles([]);
    setError(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-50 relative overflow-hidden">
      {/* Background Grains/Glows */}
      <div className="absolute inset-0 bg-[url('https://grainy-gradients.vercel.app/noise.svg')] opacity-20 pointer-events-none"></div>
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-full h-[500px] bg-blue-600/10 blur-[120px] rounded-full pointer-events-none"></div>

      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-10 sm:py-16 relative z-10">
        <div className="text-center mb-12">
          <Link href="/" className="group mb-8 inline-flex items-center gap-2">
             <Image src="/buildbid-logo.jpg" alt="BuildBid" width={40} height={40} className="h-10 w-10 rounded object-cover ring-1 ring-blue-500/30" />
             <span className="text-2xl font-bold tracking-tight text-white">BuildBid</span>
          </Link>
          <h1 className="mb-4 text-4xl font-bold tracking-tight text-white">Upload project documents</h1>
          <p className="text-lg font-light text-slate-400">Bring in plan sets, specs, photos, and CAD files to generate a review-ready draft estimate.</p>
          <div className="mx-auto mt-5 max-w-2xl rounded-2xl border border-white/5 bg-white/[0.03] px-4 py-3 text-sm text-slate-300">
            Best used as a fast first pass. Review quantities, scope, exclusions, and pricing before sending any bid externally.
          </div>
        </div>

        {!analyzing ? (
          <div className="bg-slate-900/50 border border-white/5 backdrop-blur-xl rounded-3xl p-8 shadow-2xl">
            {/* Project Name Input */}
            <div className="mb-6">
              <label htmlFor="projectName" className="block text-sm font-bold text-slate-400 uppercase tracking-wider mb-2">
                Project Name
              </label>
              <input
                id="projectName"
                type="text"
                value={projectName}
                onChange={(e) => setProjectName(e.target.value)}
                placeholder="e.g. Creek Park Phase 3, Maple Ridge Elementary..."
                className="w-full px-4 py-3 bg-slate-950/50 border border-white/10 rounded-xl text-white text-lg placeholder-slate-600 focus:outline-none focus:border-blue-500/50 focus:ring-1 focus:ring-blue-500/20 transition-all"
              />
              <p className="text-xs text-slate-600 mt-1.5">Optional — we&apos;ll auto-detect from your plans if left blank</p>
            </div>

            {!files.length ? (
              <div
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                className={`border-2 border-dashed rounded-2xl p-6 sm:p-16 text-center transition-all ${
                  isDragging ? "border-blue-500 bg-blue-500/10 scale-[1.01]" : "border-white/10 bg-white/2 hover:border-white/20"
                }`}
              >
                <div className="text-6xl mb-6">📄</div>
                <p className="text-xl font-semibold text-white mb-2">Drag and drop your documents here</p>
                <p className="text-slate-500 mb-8 font-medium">or</p>
                <button
                  onClick={() => fileInputRef.current?.click()}
                  className="inline-flex min-h-11 items-center justify-center px-8 py-3.5 bg-blue-600 text-white rounded-xl font-bold text-sm hover:bg-blue-700 transition-all shadow-lg shadow-blue-600/20 active:scale-95"
                >
                  Browse Files
                </button>
                <input
                  ref={fileInputRef}
                  type="file"
                  onChange={handleFileSelect}
                  accept="image/*,.pdf,.dwg,.dxf"
                  multiple
                  className="hidden"
                />
                <p className="text-xs text-slate-500 mt-6 font-bold uppercase tracking-widest">Up to 25 files · Max 500MB each</p>
              </div>
            ) : (
              <div className="border border-white/5 bg-white/2 rounded-2xl p-6 mb-6">
                <div className="flex items-center justify-between mb-4 border-b border-white/5 pb-4">
                  <p className="font-bold text-white flex items-center gap-2">
                    <span className="w-6 h-6 bg-blue-600 rounded flex items-center justify-center text-[10px]">{files.length}</span>
                    Files Selected
                  </p>
                  <button onClick={handleReset} className="text-red-400 hover:text-red-300 text-xs font-bold uppercase tracking-widest transition-colors" disabled={uploading}>
                    Clear All
                  </button>
                </div>
                <div className="max-h-56 overflow-auto space-y-2 pr-2 scrollbar-thin scrollbar-thumb-white/10">
                  {files.map((file, idx) => (
                    <div key={`${file.name}-${idx}`} className="flex justify-between items-center text-sm bg-slate-950/50 border border-white/5 rounded-xl p-3">
                      <span className="truncate pr-4 text-slate-200 font-medium">{file.name}</span>
                      <span className="text-slate-500 font-mono text-xs">{file.size >= 1024 * 1024 * 1024 ? `${(file.size / 1024 / 1024 / 1024).toFixed(2)} GB` : `${(file.size / 1024 / 1024).toFixed(2)} MB`}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {error && (
              <div className="mb-6 p-4 bg-red-500/10 border border-red-500/20 rounded-xl flex gap-3 animate-in fade-in slide-in-from-top-1">
                <span className="text-red-400 text-lg">⚠️</span>
                <div>
                  <p className="text-red-400 text-sm font-bold uppercase tracking-wider mb-1">Processing Error</p>
                  <p className="text-red-200 text-sm leading-relaxed">{error}</p>
                </div>
              </div>
            )}

            {!!files.length && (
              <button
                onClick={handleUpload}
                disabled={uploading}
                className="w-full min-h-11 px-8 py-4 bg-blue-600 text-white rounded-2xl font-bold text-lg hover:bg-blue-700 transition-all shadow-xl shadow-blue-600/25 disabled:opacity-50 disabled:grayscale disabled:cursor-not-allowed active:scale-[0.98]"
              >
                {uploading ? (
                  <span className="flex items-center justify-center gap-3">
                    <span className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                    {uploadProgress || "Analyzing Documents..."}
                  </span>
                ) : "Generate Professional Estimate"}
              </button>
            )}
          </div>
        ) : (
          <div className="bg-slate-900/50 border border-white/5 backdrop-blur-xl rounded-3xl p-20 text-center shadow-2xl">
            <div className="relative inline-block mb-8">
              <div className="w-20 h-20 border-4 border-blue-500/20 border-t-blue-500 rounded-full animate-spin"></div>
              <div className="absolute inset-0 flex items-center justify-center text-2xl animate-pulse">⚡</div>
            </div>
            <h2 className="text-2xl font-bold text-white mb-4 tracking-tight">AI Analysis in Progress</h2>
            <p className="text-slate-400 font-light leading-relaxed max-w-sm mx-auto">
              Our vision engine is extracting measurements and cross-referencing regional material costs...
            </p>
          </div>
        )}

        <div className="mt-12 text-center">
          <Link href="/" className="text-slate-500 hover:text-white transition-colors font-medium text-sm border-b border-transparent hover:border-white/20 pb-1">
            ← Back to Home
          </Link>
        </div>
      </div>
    </div>
  );
}
