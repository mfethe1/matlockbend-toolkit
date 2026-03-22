"use client";

import { useState, useRef, useCallback } from "react";
import { useRouter } from "next/navigation";

type VoiceState = "idle" | "recording" | "transcribing" | "estimating" | "done" | "error";

interface EstimateResult {
  estimateId: string;
  transcript: string;
  projectName: string;
  projectType: string;
  total: number;
  subtotal: number;
  markup: number;
  lineItems: number;
  lowRange: number;
  highRange: number;
  warnings: string[];
}

const QUICK_PROMPTS = [
  "200 linear feet of curb and gutter with 4-inch concrete sidewalk, about 1500 square feet",
  "3 bedroom house remodel — new drywall, paint, and hardwood floors throughout, about 1800 square feet total",
  "Commercial parking lot — 5000 square yards of asphalt paving with 2000 feet of curb and gutter and 6 catch basins",
  "Sewer line replacement, 300 feet of 8-inch PVC pipe at 6 foot depth with 3 manholes",
];

export default function VoiceEstimator() {
  const router = useRouter();
  const [state, setState] = useState<VoiceState>("idle");
  const [result, setResult] = useState<EstimateResult | null>(null);
  const [error, setError] = useState<string>("");
  const [transcript, setTranscript] = useState<string>("");
  const [textInput, setTextInput] = useState<string>("");
  const [recordingTime, setRecordingTime] = useState(0);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const startRecording = useCallback(async () => {
    try {
      setError("");
      setResult(null);
      setTranscript("");
      chunksRef.current = [];
      setRecordingTime(0);

      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });

      // Prefer webm, fall back to whatever the browser supports
      const mimeType = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
        ? "audio/webm;codecs=opus"
        : MediaRecorder.isTypeSupported("audio/webm")
          ? "audio/webm"
          : "audio/mp4";

      const recorder = new MediaRecorder(stream, { mimeType });
      mediaRecorderRef.current = recorder;

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };

      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        if (timerRef.current) clearInterval(timerRef.current);

        const blob = new Blob(chunksRef.current, { type: mimeType });
        if (blob.size < 1000) {
          setError("Recording too short. Please try again.");
          setState("idle");
          return;
        }
        await submitAudio(blob, mimeType);
      };

      recorder.start(250); // collect chunks every 250ms
      setState("recording");

      timerRef.current = setInterval(() => {
        setRecordingTime((t) => t + 1);
      }, 1000);
    } catch (err) {
      console.error("[Voice] Mic error:", err);
      setError(
        "Could not access microphone. Please allow microphone permission and try again."
      );
      setState("error");
    }
  }, []);

  const stopRecording = useCallback(() => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state === "recording") {
      mediaRecorderRef.current.stop();
      setState("transcribing");
    }
  }, []);

  async function submitAudio(blob: Blob, mimeType: string) {
    setState("transcribing");
    try {
      const ext = mimeType.includes("webm") ? "webm" : "mp4";
      const file = new File([blob], `voice.${ext}`, { type: mimeType });
      const formData = new FormData();
      formData.append("audio", file);

      setState("estimating");
      const res = await fetch("/api/voice-estimate", {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        const data = await res.json().catch(() => ({ error: "Request failed" }));
        throw new Error(data.error || `Server error ${res.status}`);
      }

      const data = await res.json();
      setTranscript(data.transcript || "");
      setResult(data);
      setState("done");
    } catch (err) {
      console.error("[Voice] Submit error:", err);
      setError(err instanceof Error ? err.message : "Failed to process audio");
      setState("error");
    }
  }

  async function submitText(text: string) {
    if (!text.trim()) return;
    setError("");
    setResult(null);
    setTranscript(text);
    setState("estimating");

    try {
      const formData = new FormData();
      formData.append("text", text);

      const res = await fetch("/api/voice-estimate", {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        const data = await res.json().catch(() => ({ error: "Request failed" }));
        throw new Error(data.error || `Server error ${res.status}`);
      }

      const data = await res.json();
      setTranscript(data.transcript || text);
      setResult(data);
      setState("done");
    } catch (err) {
      console.error("[Voice] Text submit error:", err);
      setError(err instanceof Error ? err.message : "Failed to process text");
      setState("error");
    }
  }

  function reset() {
    setState("idle");
    setResult(null);
    setError("");
    setTranscript("");
    setTextInput("");
    setRecordingTime(0);
    if (timerRef.current) clearInterval(timerRef.current);
  }

  const formatCurrency = (n: number) =>
    new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(n);

  const formatTime = (s: number) =>
    `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

  return (
    <div className="bg-white rounded-xl shadow-lg border border-gray-200 overflow-hidden">
      {/* Header */}
      <div className="bg-gradient-to-r from-blue-600 to-blue-700 px-6 py-4">
        <h2 className="text-xl font-bold text-white flex items-center gap-2">
          <span className="text-2xl">🎙️</span> Voice-to-Estimate
        </h2>
        <p className="text-blue-100 text-sm mt-1">
          Describe your project scope — get an instant bid
        </p>
      </div>

      <div className="p-6">
        {/* Recording / Input Section */}
        {(state === "idle" || state === "error") && (
          <div className="space-y-6">
            {/* Voice Record Button */}
            <div className="text-center">
              <button
                onClick={startRecording}
                className="w-24 h-24 rounded-full bg-red-500 hover:bg-red-600 text-white shadow-lg hover:shadow-xl transition-all active:scale-95 flex items-center justify-center mx-auto"
                aria-label="Start recording"
              >
                <svg className="w-10 h-10" fill="currentColor" viewBox="0 0 24 24">
                  <path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3z" />
                  <path d="M17 11c0 2.76-2.24 5-5 5s-5-2.24-5-5H5c0 3.53 2.61 6.43 6 6.92V21h2v-3.08c3.39-.49 6-3.39 6-6.92h-2z" />
                </svg>
              </button>
              <p className="text-sm text-gray-500 mt-3">
                Tap to record your scope description
              </p>
            </div>

            {/* Divider */}
            <div className="flex items-center gap-3">
              <div className="flex-1 h-px bg-gray-200" />
              <span className="text-xs text-gray-400 font-medium">OR TYPE IT</span>
              <div className="flex-1 h-px bg-gray-200" />
            </div>

            {/* Text Input */}
            <div>
              <textarea
                value={textInput}
                onChange={(e) => setTextInput(e.target.value)}
                placeholder="Describe the project scope... e.g., 'I need 200 feet of curb and gutter, 1500 SF of concrete sidewalk, and 3 manholes'"
                className="w-full h-28 px-4 py-3 border border-gray-300 rounded-lg text-sm resize-none focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
              <button
                onClick={() => submitText(textInput)}
                disabled={!textInput.trim()}
                className="mt-2 w-full py-2.5 bg-blue-600 text-white rounded-lg font-medium text-sm hover:bg-blue-700 transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
              >
                Generate Estimate
              </button>
            </div>

            {/* Quick Prompts */}
            <div>
              <p className="text-xs font-medium text-gray-500 mb-2">QUICK START</p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {QUICK_PROMPTS.map((prompt, i) => (
                  <button
                    key={i}
                    onClick={() => submitText(prompt)}
                    className="text-left px-3 py-2 text-xs text-gray-600 bg-gray-50 rounded-lg border border-gray-200 hover:bg-blue-50 hover:border-blue-300 hover:text-blue-700 transition-colors leading-snug"
                  >
                    {prompt.length > 80 ? prompt.slice(0, 80) + "..." : prompt}
                  </button>
                ))}
              </div>
            </div>

            {error && (
              <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700">
                {error}
              </div>
            )}
          </div>
        )}

        {/* Recording State */}
        {state === "recording" && (
          <div className="text-center py-8 space-y-6">
            <div className="relative inline-block">
              <div className="w-24 h-24 rounded-full bg-red-500 animate-pulse flex items-center justify-center">
                <div className="w-8 h-8 bg-white rounded-sm" />
              </div>
              <div className="absolute -inset-3 rounded-full border-2 border-red-300 animate-ping opacity-30" />
            </div>
            <div>
              <p className="text-lg font-semibold text-gray-900">
                Recording... {formatTime(recordingTime)}
              </p>
              <p className="text-sm text-gray-500 mt-1">
                Describe your project scope, quantities, and specs
              </p>
            </div>
            <button
              onClick={stopRecording}
              className="px-8 py-3 bg-gray-800 text-white rounded-lg font-medium hover:bg-gray-900 transition-colors"
            >
              Stop & Generate Estimate
            </button>
          </div>
        )}

        {/* Processing States */}
        {(state === "transcribing" || state === "estimating") && (
          <div className="text-center py-12 space-y-4">
            <div className="w-12 h-12 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mx-auto" />
            <p className="text-lg font-medium text-gray-900">
              {state === "transcribing" ? "Transcribing audio..." : "Generating estimate..."}
            </p>
            <p className="text-sm text-gray-500">
              {state === "transcribing"
                ? "Converting speech to text"
                : "AI is parsing scope and calculating costs"}
            </p>
          </div>
        )}

        {/* Result */}
        {state === "done" && result && (
          <div className="space-y-5">
            {/* Transcript */}
            {transcript && (
              <div className="p-3 bg-gray-50 rounded-lg border border-gray-200">
                <p className="text-xs font-medium text-gray-400 mb-1">TRANSCRIPT</p>
                <p className="text-sm text-gray-700 leading-relaxed">{transcript}</p>
              </div>
            )}

            {/* Summary Card */}
            <div className="bg-gradient-to-br from-green-50 to-emerald-50 rounded-lg border border-green-200 p-5">
              <div className="flex items-start justify-between mb-4">
                <div>
                  <h3 className="font-bold text-gray-900 text-lg">{result.projectName}</h3>
                  <p className="text-sm text-gray-600">
                    {result.projectType} &middot; {result.lineItems} line items &middot; {result.markup}% markup
                  </p>
                </div>
                <span className="px-2.5 py-1 bg-green-600 text-white text-xs font-bold rounded-full">
                  COMPLETE
                </span>
              </div>

              <div className="grid grid-cols-3 gap-4 mb-4">
                <div className="text-center">
                  <p className="text-xs text-gray-500">Low</p>
                  <p className="text-sm font-semibold text-gray-700">{formatCurrency(result.lowRange)}</p>
                </div>
                <div className="text-center">
                  <p className="text-xs text-gray-500">Estimate</p>
                  <p className="text-2xl font-bold text-green-700">{formatCurrency(result.total)}</p>
                </div>
                <div className="text-center">
                  <p className="text-xs text-gray-500">High</p>
                  <p className="text-sm font-semibold text-gray-700">{formatCurrency(result.highRange)}</p>
                </div>
              </div>

              <p className="text-xs text-gray-500 text-center">
                Subtotal: {formatCurrency(result.subtotal)} + {result.markup}% markup
              </p>
            </div>

            {/* Warnings */}
            {result.warnings && result.warnings.length > 0 && (
              <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg">
                <p className="text-xs font-medium text-amber-700 mb-1">WARNINGS</p>
                <ul className="text-sm text-amber-800 space-y-1">
                  {result.warnings.map((w, i) => (
                    <li key={i} className="flex gap-2">
                      <span className="shrink-0">&#x26A0;&#xFE0F;</span>
                      <span>{w}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* Actions */}
            <div className="flex gap-3">
              <button
                onClick={() => router.push(`/estimate/${result.estimateId}`)}
                className="flex-1 py-3 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 transition-colors"
              >
                View Full Estimate
              </button>
              <button
                onClick={reset}
                className="px-5 py-3 bg-gray-100 text-gray-700 rounded-lg font-medium hover:bg-gray-200 transition-colors"
              >
                New
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
