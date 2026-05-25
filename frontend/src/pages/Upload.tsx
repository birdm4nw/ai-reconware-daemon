import { useState, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { Upload as UploadIcon, File, Loader2, AlertCircle, Microscope, Cpu, ShieldCheck, Network } from "lucide-react";
import { uploadFile, analyzeFile, type ModelScores } from "../lib/api";
import VerdictBadge from "../components/VerdictBadge";
import { modelLean, maliciousProbability } from "../lib/scores";

type Step = "upload" | "analyzing" | "result";

export default function UploadPage() {
  const navigate = useNavigate();
  const [step, setStep] = useState<Step>("upload");
  const [dragging, setDragging] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [provenance, setProvenance] = useState("");
  const [analystNotes, setAnalystNotes] = useState("");
  const [error, setError] = useState("");
  const [result, setResult] = useState<{ fileId: string; analysisId: string; verdict: string; confidence: number; modelScores: ModelScores } | null>(null);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const dropped = e.dataTransfer.files[0];
    if (dropped) setFile(dropped);
  }, []);

  const handleSubmit = async () => {
    if (!file) return;
    setError("");
    setStep("analyzing");
    try {
      const uploadRes = await uploadFile(file, provenance, analystNotes);
      const analyzeRes = await analyzeFile(uploadRes.file_id);
      setResult({
        fileId: uploadRes.file_id,
        analysisId: analyzeRes.analysis_id,
        verdict: analyzeRes.analysis.verdict,
        confidence: analyzeRes.analysis.confidence,
        modelScores: analyzeRes.analysis.model_scores,
      });
      setStep("result");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Unknown error";
      setError(msg);
      setStep("upload");
    }
  };

  return (
    <div className="p-4 sm:p-6 max-w-2xl mx-auto space-y-4 sm:space-y-6">
      <div>
        <h1 className="text-xl sm:text-2xl font-bold text-white flex items-center gap-2.5">
          <Microscope className="w-5 h-5 sm:w-6 sm:h-6 text-indigo-400" />
          New Analysis
        </h1>
        <p className="text-xs text-indigo-300/40 mt-1 font-medium">Submit a binary for ML-based malware classification</p>
      </div>

      {/* Context card — only on the upload step, hidden when analyzing/result */}
      {step === "upload" && (
        <div className="card space-y-3 overflow-hidden">
          <div className="absolute inset-0 bg-gradient-to-br from-indigo-500/[0.04] via-transparent to-fuchsia-500/[0.04] pointer-events-none rounded-2xl" />
          <div className="relative z-10 space-y-3">
            <p className="text-xs text-gray-400 leading-relaxed">
              Drop a binary executable below. ReconWare converts the raw bytes into a 224×224 grayscale
              image (<a href="https://vision.ece.ucsb.edu/research/signal-processing-malware-analysis"
                target="_blank" rel="noreferrer"
                className="text-indigo-300 hover:text-indigo-200 underline decoration-dotted underline-offset-2">Nataraj 2011</a>),
              then runs it through an ensemble of three convolutional networks.
            </p>
            <div className="grid grid-cols-3 gap-2 pt-1">
              <ContextItem icon={<Cpu className="w-3 h-3" />} label="3 CNN models" />
              <ContextItem icon={<ShieldCheck className="w-3 h-3" />} label="Ensemble verdict" />
              <ContextItem icon={<Network className="w-3 h-3" />} label="Telegram notify" />
            </div>
          </div>
        </div>
      )}

      {step === "upload" && (
        <>
          {/* Drop zone */}
          <div
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
            onClick={() => document.getElementById("file-input")?.click()}
            className={`
              border-2 border-dashed rounded-2xl p-6 sm:p-12 text-center cursor-pointer transition-all duration-300
              ${dragging
                ? "border-indigo-500/60 bg-indigo-500/[0.06] shadow-glow"
                : "border-indigo-500/15 hover:border-indigo-500/30 hover:bg-indigo-500/[0.03]"
              }
            `}
          >
            <input
              id="file-input"
              type="file"
              className="hidden"
              onChange={(e) => e.target.files?.[0] && setFile(e.target.files[0])}
            />
            <UploadIcon className="mx-auto mb-4 text-indigo-400/30 w-12 h-12" />
            {file ? (
              <div className="space-y-1.5">
                <div className="flex items-center justify-center gap-2 text-indigo-300">
                  <File className="w-4 h-4" />
                  <span className="text-sm font-semibold">{file.name}</span>
                </div>
                <p className="text-xs text-indigo-300/30">{(file.size / 1024).toFixed(1)} KB</p>
              </div>
            ) : (
              <>
                <p className="text-sm text-gray-400 font-medium">Drop a Windows PE binary here or click to browse</p>
                <p className="text-xs text-indigo-300/25 mt-2">.exe .dll .sys .scr .cpl .drv .ocx</p>
                <p className="text-[10px] text-indigo-300/20 mt-1">trained on Windows PE only — see Workflow for details</p>
              </>
            )}
          </div>

          {/* Metadata */}
          <div className="card space-y-4">
            <h2 className="text-sm font-semibold text-gray-200">Sample Metadata</h2>
            <div>
              <label className="block text-xs text-indigo-300/40 mb-1.5 font-medium">Provenance / Source</label>
              <input
                className="input"
                placeholder="e.g. Phishing email attachment, suspicious download..."
                value={provenance}
                onChange={(e) => setProvenance(e.target.value)}
              />
            </div>
            <div>
              <label className="block text-xs text-indigo-300/40 mb-1.5 font-medium">Analyst Notes</label>
              <textarea
                className="input resize-none h-20"
                placeholder="Initial observations, context, suspected campaign..."
                value={analystNotes}
                onChange={(e) => setAnalystNotes(e.target.value)}
              />
            </div>
          </div>

          {error && (
            <div className="flex items-center gap-2 text-red-400 text-sm rounded-xl p-3.5"
              style={{ background: "rgba(239, 68, 68, 0.08)", border: "1px solid rgba(239, 68, 68, 0.15)" }}>
              <AlertCircle className="w-4 h-4 shrink-0" />
              {error}
            </div>
          )}

          <button
            className="btn-primary w-full"
            disabled={!file}
            onClick={handleSubmit}
          >
            Analyze Binary
          </button>
        </>
      )}

      {step === "analyzing" && (
        <div className="card flex flex-col items-center gap-5 py-20">
          <div className="relative">
            <div className="absolute inset-0 rounded-full bg-indigo-500/20 animate-ping" />
            <Loader2 className="relative w-10 h-10 text-indigo-400 animate-spin" />
          </div>
          <div className="text-center">
            <p className="text-sm font-semibold text-white">{file?.name}</p>
            <p className="text-xs text-indigo-300/30 mt-1.5">Running 3 ML models...</p>
          </div>
        </div>
      )}

      {step === "result" && result && (() => {
        const malProb = maliciousProbability({
          verdict: result.verdict as "malicious" | "benign",
          confidence: result.confidence,
        });
        return (
        <div className="space-y-4">
          {/* Verdict */}
          <div className="card text-center space-y-4 py-10 overflow-hidden">
            <div className={`absolute inset-0 bg-gradient-to-br pointer-events-none rounded-2xl ${
              result.verdict === "malicious" ? "from-red-500/[0.06] to-transparent" : "from-emerald-500/[0.06] to-transparent"
            }`} />
            <div className="relative z-10">
              <p className="text-[11px] text-indigo-300/40 uppercase tracking-[0.2em] font-medium">Classification Result</p>
              <div className="mt-3">
                <VerdictBadge verdict={result.verdict as "malicious" | "benign"} size="lg" />
              </div>
              <p className="text-4xl font-bold text-white mt-3">{(result.confidence * 100).toFixed(1)}%</p>
              <p className="text-xs text-indigo-300/25 mt-1">confidence in the verdict</p>
              <p className="text-[10px] text-indigo-300/40 mt-2.5 font-mono">
                ensemble malicious probability: {(malProb * 100).toFixed(1)}%
              </p>
            </div>
          </div>

          {/* Per-model scores */}
          <div className="card space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-gray-200">Per-Model Scores</h2>
              <span className="text-[9px] text-indigo-300/30 uppercase tracking-wider">P(malicious)</span>
            </div>
            {Object.entries(result.modelScores).map(([name, score]) => {
              const lean = modelLean(score);
              return (
                <div key={name}>
                  <div className="flex justify-between items-center text-xs mb-1.5 gap-2">
                    <span className="text-gray-400 font-medium">{name}</span>
                    <div className="flex items-center gap-2">
                      <span className={`text-[10px] px-2 py-0.5 rounded-md border font-medium ${lean.chipCls}`}>
                        {lean.label}
                      </span>
                      <span className={`${lean.textCls} font-mono w-12 text-right`}>
                        {(score * 100).toFixed(1)}%
                      </span>
                    </div>
                  </div>
                  <div className="w-full bg-indigo-950/50 rounded-full h-1.5">
                    <div
                      className={`h-1.5 rounded-full transition-all duration-500 ${lean.barCls}`}
                      style={{ width: `${score * 100}%` }}
                    />
                  </div>
                </div>
              );
            })}
            <p className="text-[10px] text-indigo-300/30 leading-relaxed pt-2 border-t border-indigo-500/[0.06]">
              Each model outputs <span className="font-mono">P(malicious)</span> in [0, 1]. The ensemble averages them; verdict = malicious if mean ≥ 0.5.
            </p>
          </div>

          {/* Actions */}
          <div className="flex gap-3">
            <button className="btn-ghost flex-1" onClick={() => { setStep("upload"); setFile(null); setResult(null); }}>
              Upload Another
            </button>
            <button
              className="btn-primary flex-1"
              onClick={() => navigate(`/analysis/${result.analysisId}`)}
            >
              Deep Dive Analysis
            </button>
          </div>
        </div>
        );
      })()}
    </div>
  );
}

function ContextItem({ icon, label }: { icon: React.ReactNode; label: string }) {
  return (
    <div className="flex items-center gap-1.5 text-[10px] text-indigo-300/60 font-medium">
      <span className="text-indigo-400">{icon}</span>
      <span className="truncate">{label}</span>
    </div>
  );
}
