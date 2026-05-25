import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { getAnalysis, runDeepDive, type Analysis as AnalysisType, type DeepDive } from "../lib/api";
import VerdictBadge from "../components/VerdictBadge";
import { Loader2, Microscope, AlertTriangle, Hash, FileType, Activity, Zap, Eye, Globe, ExternalLink } from "lucide-react";
import { modelLean, maliciousProbability } from "../lib/scores";

export default function AnalysisPage() {
  const { id } = useParams<{ id: string }>();
  const [analysis, setAnalysis] = useState<AnalysisType | null>(null);
  const [deepDive, setDeepDive] = useState<DeepDive | null>(null);
  const [loading, setLoading] = useState(true);
  const [diving, setDiving] = useState(false);
  const [filename, setFilename] = useState("");
  const [sha256, setSha256] = useState("");

  useEffect(() => {
    if (!id) return;
    getAnalysis(id).then((data) => {
      setAnalysis(data.analysis);
      setFilename(data.file?.filename ?? "");
      setSha256(data.file?.sha256 ?? "");
      if (data.deep_dives?.length > 0) setDeepDive(data.deep_dives[0]);
      setLoading(false);
    });
  }, [id]);

  const handleDeepDive = async () => {
    if (!id) return;
    setDiving(true);
    const res = await runDeepDive(id);
    setDeepDive(res.deep_dive);
    setDiving(false);
  };

  if (loading) return <div className="p-6 text-sm text-indigo-400/30">Loading...</div>;
  if (!analysis) return <div className="p-6 text-sm text-red-400">Analysis not found.</div>;

  return (
    <div className="p-4 sm:p-6 max-w-3xl mx-auto space-y-4 sm:space-y-6">
      <div>
        <h1 className="text-lg sm:text-2xl font-bold text-white break-all">{filename || "Binary Analysis"}</h1>
        <p className="text-[10px] sm:text-xs text-indigo-300/30 mt-1 font-mono break-all">{id}</p>
      </div>

      {/* Main result */}
      <div className="card overflow-hidden">
        <div className={`absolute inset-0 bg-gradient-to-br pointer-events-none rounded-2xl ${
          analysis.verdict === "malicious" ? "from-red-500/[0.05] to-transparent" : "from-emerald-500/[0.05] to-transparent"
        }`} />
        <div className="relative z-10">
          <div className="flex items-center justify-between mb-5">
            <h2 className="text-sm font-semibold text-gray-200">ML Classification</h2>
            <VerdictBadge verdict={analysis.verdict} size="lg" />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <Metric
              label="Confidence in verdict"
              value={`${(analysis.confidence * 100).toFixed(1)}%`}
              sub={analysis.verdict === "malicious" ? "this is malicious" : "this is benign"}
            />
            <Metric
              label="Malicious probability"
              value={`${(maliciousProbability({
                verdict: analysis.verdict,
                confidence: analysis.confidence,
                ensembleScore: analysis.ensemble_score,
              }) * 100).toFixed(1)}%`}
              sub="ensemble mean — threshold = 50%"
            />
          </div>

          {analysis.model_scores && (
            <div className="mt-5 space-y-2.5">
              <div className="flex items-center justify-between">
                <p className="text-[11px] text-indigo-300/35 uppercase tracking-wider font-medium">Per-Model Scores</p>
                <span className="text-[9px] text-indigo-300/30 uppercase tracking-wider">P(malicious)</span>
              </div>
              {Object.entries(analysis.model_scores).map(([name, score]) => {
                const s = score as number;
                const lean = modelLean(s);
                return (
                  <div key={name}>
                    <div className="flex justify-between items-center text-xs mb-1 gap-2">
                      <span className="text-gray-400 font-medium">{name}</span>
                      <div className="flex items-center gap-2">
                        <span className={`text-[10px] px-2 py-0.5 rounded-md border font-medium ${lean.chipCls}`}>
                          {lean.label}
                        </span>
                        <span className={`${lean.textCls} font-mono w-12 text-right`}>
                          {(s * 100).toFixed(1)}%
                        </span>
                      </div>
                    </div>
                    <div className="w-full bg-indigo-950/50 rounded-full h-1.5">
                      <div
                        className={`h-1.5 rounded-full transition-all duration-500 ${lean.barCls}`}
                        style={{ width: `${s * 100}%` }}
                      />
                    </div>
                  </div>
                );
              })}
              <p className="text-[10px] text-indigo-300/30 leading-relaxed pt-2 border-t border-indigo-500/[0.06]">
                Each model outputs <span className="font-mono">P(malicious)</span> in [0, 1]. The ensemble averages them; verdict = malicious if mean ≥ 0.5.
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Binary Visualization */}
      {sha256 && (
        <div className="card">
          <h2 className="text-sm font-semibold text-gray-200 flex items-center gap-2 mb-3">
            <Eye className="w-4 h-4 text-indigo-400" />
            Binary Visualization
          </h2>
          <p className="text-[10px] text-indigo-300/30 mb-3">
            Grayscale image generated from the raw binary bytes (Nataraj, 2011). This representation is fed to the ML ensemble for classification.
          </p>
          <div className="flex justify-center rounded-xl p-4" style={{ background: "rgba(99, 102, 241, 0.04)" }}>
            <img
              src={`/api/visualization/${sha256}`}
              alt="Binary visualization"
              className="max-w-[256px] max-h-[256px] rounded-lg"
              style={{ imageRendering: "pixelated", border: "1px solid rgba(99, 102, 241, 0.12)" }}
              onError={(e) => {
                (e.target as HTMLImageElement).parentElement!.style.display = "none";
              }}
            />
          </div>
          <p className="text-[10px] text-indigo-300/20 mt-2.5 font-mono text-center">{sha256}</p>
        </div>
      )}

      {/* Deep Dive section */}
      {!deepDive && !diving && (
        <div className="card text-center space-y-4 py-10">
          <Microscope className="mx-auto w-10 h-10 text-indigo-400/20" />
          <p className="text-sm text-gray-400 font-medium">
            Run a deep-dive analysis with the AI agent for detailed reverse engineering insights.
          </p>
          <button className="btn-primary mx-auto" onClick={handleDeepDive}>
            Run Deep Dive
          </button>
        </div>
      )}

      {diving && (
        <div className="card flex flex-col items-center gap-5 py-14">
          <div className="relative">
            <div className="absolute inset-0 rounded-full bg-indigo-500/20 animate-ping" />
            <Loader2 className="relative w-8 h-8 text-indigo-400 animate-spin" />
          </div>
          <p className="text-sm text-gray-400 font-medium">Agent is analyzing the binary...</p>
          <p className="text-xs text-indigo-300/25">Extracting strings, scanning YARA rules, generating report...</p>
        </div>
      )}

      {deepDive && (
        <div className="space-y-4">
          {/* File Info */}
          <div className="card grid grid-cols-2 gap-4">
            <Metric icon={<FileType className="w-3.5 h-3.5" />} label="File Type" value={deepDive.file_type || "Unknown"} />
            <Metric icon={<Activity className="w-3.5 h-3.5" />} label="Entropy" value={`${deepDive.entropy?.toFixed(3) ?? "—"}`}
              sub={deepDive.entropy > 7 ? "High — possible packing" : "Normal range"} />
          </div>

          {/* VirusTotal threat intelligence */}
          {deepDive.virustotal_data && (
            <VirusTotalCard vt={deepDive.virustotal_data} />
          )}

          {/* YARA Matches */}
          {deepDive.yara_matches?.length > 0 && (
            <div className="card space-y-3">
              <h2 className="text-sm font-semibold text-gray-200 flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-amber-400" />
                YARA Matches ({deepDive.yara_matches.length})
              </h2>
              {deepDive.yara_matches.map((m, i) => (
                <div key={i} className="rounded-xl p-3.5 space-y-1.5" style={{ background: "rgba(251, 191, 36, 0.04)", border: "1px solid rgba(251, 191, 36, 0.1)" }}>
                  <p className="text-xs font-semibold text-amber-400">{m.rule}</p>
                  <p className="text-xs text-gray-400">{m.description}</p>
                  <div className="flex flex-wrap gap-1 mt-1">
                    {m.matched_patterns?.map((p, j) => (
                      <code key={j} className="text-[10px] px-2 py-0.5 rounded-md text-gray-300 font-mono" style={{ background: "rgba(251, 191, 36, 0.06)" }}>{p}</code>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Suspicious strings */}
          {deepDive.strings_found?.length > 0 && (
            <div className="card space-y-2.5">
              <h2 className="text-sm font-semibold text-gray-200 flex items-center gap-2">
                <Hash className="w-4 h-4 text-indigo-400" />
                Suspicious Strings ({deepDive.strings_found.length})
              </h2>
              <div className="rounded-xl p-3.5 max-h-48 overflow-y-auto space-y-1" style={{ background: "rgba(99, 102, 241, 0.04)" }}>
                {deepDive.strings_found.map((s, i) => (
                  <code key={i} className="block text-[11px] text-indigo-300/70 break-all font-mono">{s}</code>
                ))}
              </div>
            </div>
          )}

          {/* Agent Summary */}
          {deepDive.agent_summary && (
            <div className="card space-y-3">
              <h2 className="text-sm font-semibold text-gray-200 flex items-center gap-2">
                <Zap className="w-4 h-4 text-fuchsia-400" />
                Agent Analysis
              </h2>
              <p className="text-sm text-gray-300 leading-relaxed">{deepDive.agent_summary}</p>
              {deepDive.impact_assessment && (
                <div className="rounded-xl p-4" style={{ background: "rgba(239, 68, 68, 0.06)", border: "1px solid rgba(239, 68, 68, 0.12)" }}>
                  <p className="text-xs font-semibold text-red-400 mb-1.5">Impact Assessment</p>
                  <p className="text-xs text-gray-300 leading-relaxed">{deepDive.impact_assessment}</p>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function Metric({ label, value, sub, icon }: { label: string; value: string; sub?: string; icon?: React.ReactNode }) {
  return (
    <div>
      <p className="text-[10px] text-indigo-300/35 uppercase tracking-wider flex items-center gap-1 mb-1 font-medium">
        {icon}{label}
      </p>
      <p className="text-sm font-semibold text-white">{value}</p>
      {sub && <p className="text-[10px] text-indigo-300/25 mt-0.5">{sub}</p>}
    </div>
  );
}

import type { VirusTotalData } from "../lib/api";

function VirusTotalCard({ vt }: { vt: VirusTotalData }) {
  // When VT couldn't answer — show a muted card explaining why
  if (!vt.available) {
    return (
      <div className="card space-y-2">
        <h2 className="text-sm font-semibold text-gray-200 flex items-center gap-2">
          <Globe className="w-4 h-4 text-indigo-400/60" />
          Threat Intelligence (VirusTotal)
        </h2>
        <p className="text-xs text-indigo-300/40">{vt.reason}</p>
        <p className="text-[11px] text-gray-400 leading-relaxed">
          When a sample is not in VT, it is either novel (recently compiled, internal
          tool, or zero-day) or simply has never been submitted. The verdict above
          relies on static analysis and the ML ensemble alone in this case.
        </p>
        {vt.permalink && (
          <a href={vt.permalink} target="_blank" rel="noreferrer"
             className="text-[11px] text-indigo-300 hover:text-indigo-200 inline-flex items-center gap-1">
            Search this hash on VirusTotal <ExternalLink className="w-3 h-3" />
          </a>
        )}
      </div>
    );
  }

  // Color the verdict pill by VT verdict
  const verdictStyles: Record<string, string> = {
    malicious: "bg-rose-500/15 text-rose-300 border-rose-500/30",
    suspicious: "bg-amber-500/15 text-amber-300 border-amber-500/30",
    clean: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
    unknown: "bg-indigo-500/10 text-indigo-300/70 border-indigo-500/20",
  };
  const verdictCls = verdictStyles[vt.verdict ?? "unknown"];

  const stats = vt.stats!;
  const total = vt.total_engines ?? 0;
  const malPct = total ? (stats.malicious / total) * 100 : 0;
  const susPct = total ? (stats.suspicious / total) * 100 : 0;
  const cleanPct = total ? ((stats.harmless + stats.undetected) / total) * 100 : 0;

  return (
    <div className="card space-y-4 overflow-hidden">
      <div className="absolute inset-0 bg-gradient-to-br from-indigo-500/[0.03] to-transparent pointer-events-none rounded-2xl" />
      <div className="relative z-10 space-y-4">
        <div className="flex items-start justify-between gap-3">
          <h2 className="text-sm font-semibold text-gray-200 flex items-center gap-2">
            <Globe className="w-4 h-4 text-indigo-400" />
            Threat Intelligence (VirusTotal)
          </h2>
          <span className={`text-[10px] px-2.5 py-1 rounded-full font-bold border uppercase tracking-wider ${verdictCls}`}>
            {vt.verdict}
          </span>
        </div>

        {/* Detection ratio */}
        <div className="grid grid-cols-3 gap-4">
          <Metric label="Detection ratio" value={vt.detection_ratio ?? "—"}
                  sub={`of ${total} engines`} />
          <Metric label="Threat family" value={vt.family || "—"}
                  sub={vt.family ? "VT community classification" : "no classification"} />
          <Metric label="First seen" value={vt.first_seen?.slice(0, 10) ?? "—"}
                  sub={vt.last_analysis ? `last rescan ${vt.last_analysis.slice(0, 10)}` : ""} />
        </div>

        {/* Stacked bar showing distribution */}
        <div>
          <div className="flex h-2 rounded-full overflow-hidden bg-indigo-950/60">
            <div className="bg-rose-500" style={{ width: `${malPct}%` }} title={`malicious: ${stats.malicious}`} />
            <div className="bg-amber-500" style={{ width: `${susPct}%` }} title={`suspicious: ${stats.suspicious}`} />
            <div className="bg-emerald-500" style={{ width: `${cleanPct}%` }} title={`clean/undetected: ${stats.harmless + stats.undetected}`} />
          </div>
          <div className="flex justify-between text-[10px] text-indigo-300/40 mt-1.5 font-mono">
            <span>{stats.malicious} malicious</span>
            <span>{stats.suspicious} suspicious</span>
            <span>{stats.harmless + stats.undetected} clean</span>
          </div>
        </div>

        {/* Top flagged engines */}
        {vt.top_flagged_engines && vt.top_flagged_engines.length > 0 && (
          <div>
            <p className="text-[10px] text-indigo-300/35 uppercase tracking-wider font-medium mb-2">
              Sample of flagged engines
            </p>
            <div className="flex flex-wrap gap-1.5">
              {vt.top_flagged_engines.map((e) => (
                <span key={e.engine}
                      className="text-[10px] px-2 py-0.5 rounded-md font-mono border bg-rose-500/[0.06] border-rose-500/15 text-rose-300/80">
                  {e.engine}: {e.result}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Tags */}
        {vt.tags && vt.tags.length > 0 && (
          <div>
            <p className="text-[10px] text-indigo-300/35 uppercase tracking-wider font-medium mb-2">
              VT tags
            </p>
            <div className="flex flex-wrap gap-1">
              {vt.tags.slice(0, 10).map((tag) => (
                <span key={tag} className="text-[10px] px-2 py-0.5 rounded-md text-indigo-300/70 bg-indigo-500/[0.06] border border-indigo-500/15">
                  {tag}
                </span>
              ))}
            </div>
          </div>
        )}

        {vt.permalink && (
          <a href={vt.permalink} target="_blank" rel="noreferrer"
             className="text-[11px] text-indigo-300 hover:text-indigo-200 inline-flex items-center gap-1 pt-1">
            Open full VirusTotal report <ExternalLink className="w-3 h-3" />
          </a>
        )}
      </div>
    </div>
  );
}
