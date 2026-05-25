import { useEffect, useState } from "react";
import {
  Upload, Image as ImageIcon, Cpu, GitMerge, Database, Bell,
  Microscope, Sparkles, Workflow as WorkflowIcon, Play, Pause, ChevronRight,
  type LucideIcon,
} from "lucide-react";
import clsx from "clsx";

interface Stage {
  id: number;
  title: string;
  short: string;
  description: string;
  icon: LucideIcon;
  tech: string[];
  /** Accent color for this stage card. */
  accent: "indigo" | "violet" | "fuchsia" | "emerald" | "amber" | "rose" | "cyan";
}

const STAGES: Stage[] = [
  {
    id: 1,
    title: "Submission",
    short: "Analyst uploads a binary",
    description:
      "An authenticated analyst drops a binary (.exe, .dll, .bin, etc.) into the web UI along with optional provenance and notes. The file is hashed (SHA-256), checked for duplicates, and persisted to Azure Blob Storage.",
    icon: Upload,
    tech: ["React", "TypeScript", "Multipart upload"],
    accent: "indigo",
  },
  {
    id: 2,
    title: "Visualization",
    short: "Bytes → grayscale image",
    description:
      "Backend converts the raw byte stream into a 224×224 grayscale RGB image using the technique from Nataraj et al. (2011). Each byte becomes one pixel — structural patterns of the binary become spatial features the CNNs can learn.",
    icon: ImageIcon,
    tech: ["NumPy", "Pillow", "TensorFlow"],
    accent: "violet",
  },
  {
    id: 3,
    title: "Parallel Inference",
    short: "Three CNNs vote",
    description:
      "Three models run on the visualization in parallel: a CustomCNN trained from scratch (96.0%), a fine-tuned ResNet50 (90.9%) and a fine-tuned EfficientNetB0 (94.5%). Each emits a probability that the sample is malicious.",
    icon: Cpu,
    tech: ["CustomCNN", "ResNet50", "EfficientNetB0"],
    accent: "fuchsia",
  },
  {
    id: 4,
    title: "Ensemble Decision",
    short: "Mean → verdict",
    description:
      "Outputs are averaged and thresholded at 0.5 → final verdict: malicious or benign. The ensemble smooths out single-model failures on borderline samples and produces a calibrated confidence score.",
    icon: GitMerge,
    tech: ["NumPy", "Soft voting"],
    accent: "cyan",
  },
  {
    id: 5,
    title: "Persistence",
    short: "Store everything",
    description:
      "The verdict, confidence, per-model scores and the binary's blob URL are written to PostgreSQL. The grayscale visualization is saved next to the binary for later review and is served back to the UI.",
    icon: Database,
    tech: ["PostgreSQL 16", "Azure Blob", "SQLAlchemy"],
    accent: "emerald",
  },
  {
    id: 6,
    title: "Notification",
    short: "Telegram alert",
    description:
      "The backend posts a Telegram message to the configured chat with the verdict, confidence, filename and the visualization PNG attached. The analyst gets the result on their phone in seconds.",
    icon: Bell,
    tech: ["Telegram Bot API", "sendPhoto"],
    accent: "amber",
  },
  {
    id: 7,
    title: "Deep Dive",
    short: "Static analysis",
    description:
      "On demand, an agent extracts printable strings, computes Shannon entropy, identifies the file type via libmagic and runs YARA-style heuristic rules against the bytes. Findings are persisted alongside the analysis.",
    icon: Microscope,
    tech: ["python-magic", "Custom YARA", "Entropy"],
    accent: "rose",
  },
  {
    id: 8,
    title: "LLM Synthesis",
    short: "On-prem agent summary",
    description:
      "The static-analysis findings are sent to a local Ollama instance (llama3.2:3b) running on the analyst's own machine, reached via a Cloudflare Tunnel. The model produces an executive summary + impact assessment. Sensitive data never leaves the analyst's premises.",
    icon: Sparkles,
    tech: ["Ollama", "llama3.2:3b", "Cloudflare Tunnel"],
    accent: "fuchsia",
  },
];

const ACCENT_CLASSES: Record<Stage["accent"], { glow: string; ring: string; text: string; bg: string }> = {
  indigo:   { glow: "shadow-[0_0_40px_-8px_rgba(99,102,241,0.5)]",  ring: "ring-indigo-400/40",  text: "text-indigo-300",  bg: "from-indigo-500/15" },
  violet:   { glow: "shadow-[0_0_40px_-8px_rgba(139,92,246,0.5)]",  ring: "ring-violet-400/40",  text: "text-violet-300",  bg: "from-violet-500/15" },
  fuchsia:  { glow: "shadow-[0_0_40px_-8px_rgba(217,70,239,0.5)]",  ring: "ring-fuchsia-400/40", text: "text-fuchsia-300", bg: "from-fuchsia-500/15" },
  emerald:  { glow: "shadow-[0_0_40px_-8px_rgba(52,211,153,0.5)]",  ring: "ring-emerald-400/40", text: "text-emerald-300", bg: "from-emerald-500/15" },
  amber:    { glow: "shadow-[0_0_40px_-8px_rgba(251,191,36,0.5)]",  ring: "ring-amber-400/40",   text: "text-amber-300",   bg: "from-amber-500/15" },
  rose:     { glow: "shadow-[0_0_40px_-8px_rgba(244,114,182,0.5)]", ring: "ring-rose-400/40",    text: "text-rose-300",    bg: "from-rose-500/15" },
  cyan:     { glow: "shadow-[0_0_40px_-8px_rgba(34,211,238,0.5)]",  ring: "ring-cyan-400/40",    text: "text-cyan-300",    bg: "from-cyan-500/15" },
};

const AUTOPLAY_MS = 3500;

export default function WorkflowPage() {
  const [active, setActive] = useState(0);
  const [playing, setPlaying] = useState(true);
  const [progress, setProgress] = useState(0);

  // Autoplay through stages
  useEffect(() => {
    if (!playing) return;
    setProgress(0);

    const interval = setInterval(() => {
      setProgress((p) => {
        const next = p + 100 / (AUTOPLAY_MS / 100);
        if (next >= 100) {
          setActive((a) => (a + 1) % STAGES.length);
          return 0;
        }
        return next;
      });
    }, 100);

    return () => clearInterval(interval);
  }, [playing, active]);

  const stage = STAGES[active];
  const accent = ACCENT_CLASSES[stage.accent];

  return (
    <div className="p-4 sm:p-6 max-w-5xl mx-auto space-y-5 sm:space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <h1 className="text-xl sm:text-2xl font-bold text-white flex items-center gap-2.5">
            <WorkflowIcon className="w-5 h-5 sm:w-6 sm:h-6 text-indigo-400" />
            Workflow
          </h1>
          <p className="text-xs text-indigo-300/40 mt-1 font-medium">
            How a binary travels through ReconWare — from upload to AI synthesis
          </p>
        </div>

        {/* Play / pause */}
        <button
          onClick={() => setPlaying((p) => !p)}
          className="btn-ghost shrink-0 flex items-center gap-1.5 text-xs !px-3 !py-2"
          title={playing ? "Pause autoplay" : "Resume autoplay"}
        >
          {playing ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
          <span className="hidden sm:inline">{playing ? "Pause" : "Play"}</span>
        </button>
      </div>

      {/* Stage selector — horizontal scroll on mobile */}
      <div className="overflow-x-auto -mx-4 sm:mx-0 px-4 sm:px-0">
        <div className="flex gap-2 min-w-max sm:min-w-0 sm:flex-wrap">
          {STAGES.map((s, i) => {
            const ac = ACCENT_CLASSES[s.accent];
            const Icon = s.icon;
            const isActive = i === active;
            return (
              <button
                key={s.id}
                onClick={() => { setActive(i); setProgress(0); }}
                className={clsx(
                  "flex items-center gap-2 px-3 py-1.5 rounded-full text-[11px] font-medium transition-all duration-300 border whitespace-nowrap",
                  isActive
                    ? `bg-indigo-500/15 ${ac.text} ${ac.ring} ring-1 border-transparent`
                    : "text-gray-500 border-indigo-500/10 hover:border-indigo-500/25 hover:text-indigo-300/70"
                )}
              >
                <Icon className="w-3 h-3" />
                <span>{s.id}. {s.title}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Progress bar */}
      <div className="h-0.5 bg-indigo-500/[0.06] rounded-full overflow-hidden">
        <div
          className="h-full bg-gradient-to-r from-indigo-500 via-violet-500 to-fuchsia-500 transition-all duration-100 ease-linear"
          style={{ width: playing ? `${progress}%` : "100%" }}
        />
      </div>

      {/* Active stage card */}
      <div className="grid grid-cols-1 lg:grid-cols-5 gap-4">
        {/* Big icon panel */}
        <div className="lg:col-span-2">
          <div className={clsx("card relative overflow-hidden transition-all duration-500", accent.glow)}>
            <div className={clsx(
              "absolute inset-0 bg-gradient-to-br to-transparent pointer-events-none rounded-2xl",
              accent.bg
            )} />
            <div className="relative z-10 flex flex-col items-center justify-center py-10 sm:py-14">
              <div className={clsx(
                "w-20 h-20 sm:w-24 sm:h-24 rounded-2xl flex items-center justify-center mb-5 relative",
                "bg-gradient-to-br from-indigo-500 via-violet-500 to-fuchsia-600",
              )}>
                <div className="absolute inset-0 rounded-2xl bg-gradient-to-br from-indigo-500 via-violet-500 to-fuchsia-600 blur-xl opacity-60" />
                <stage.icon className="relative w-9 h-9 sm:w-11 sm:h-11 text-white" strokeWidth={1.5} />
              </div>
              <p className="text-[10px] text-indigo-300/40 uppercase tracking-[0.2em] font-medium">
                Step {stage.id} of {STAGES.length}
              </p>
              <h2 className="text-2xl sm:text-3xl font-bold text-white mt-2 text-center px-4">{stage.title}</h2>
              <p className={clsx("text-xs mt-1 font-medium text-center", accent.text)}>{stage.short}</p>
            </div>
          </div>
        </div>

        {/* Description + tech badges */}
        <div className="lg:col-span-3 space-y-3 sm:space-y-4">
          <div className="card space-y-3">
            <h3 className="text-[10px] text-indigo-300/40 uppercase tracking-[0.2em] font-medium">What happens</h3>
            <p className="text-sm text-gray-300 leading-relaxed">{stage.description}</p>
          </div>
          <div className="card space-y-3">
            <h3 className="text-[10px] text-indigo-300/40 uppercase tracking-[0.2em] font-medium">Stack at this step</h3>
            <div className="flex flex-wrap gap-2">
              {stage.tech.map((t) => (
                <span
                  key={t}
                  className={clsx(
                    "text-[11px] px-2.5 py-1 rounded-md font-mono font-medium border",
                    "bg-indigo-500/[0.06] border-indigo-500/15 text-indigo-300/80"
                  )}
                >
                  {t}
                </span>
              ))}
            </div>
          </div>
          {/* Next-step hint */}
          {active < STAGES.length - 1 && (
            <button
              onClick={() => { setActive((a) => a + 1); setProgress(0); }}
              className="w-full card hover:border-indigo-500/[0.25] transition-colors text-left flex items-center justify-between group"
            >
              <div className="min-w-0">
                <p className="text-[10px] text-indigo-300/40 uppercase tracking-[0.2em] font-medium">Next</p>
                <p className="text-sm text-gray-200 font-medium truncate mt-1">
                  {STAGES[active + 1].title} — {STAGES[active + 1].short}
                </p>
              </div>
              <ChevronRight className="w-5 h-5 text-indigo-400/40 group-hover:text-indigo-300 group-hover:translate-x-0.5 transition-all shrink-0 ml-3" />
            </button>
          )}
        </div>
      </div>

      {/* Mini map — visual sequence */}
      <div className="card">
        <h3 className="text-[10px] text-indigo-300/40 uppercase tracking-[0.2em] font-medium mb-4">Full pipeline</h3>
        <div className="overflow-x-auto -mx-5 px-5 pb-1">
          <div className="flex items-center gap-2 min-w-max">
            {STAGES.map((s, i) => {
              const ac = ACCENT_CLASSES[s.accent];
              const Icon = s.icon;
              const isActive = i === active;
              return (
                <div key={s.id} className="flex items-center gap-2">
                  <button
                    onClick={() => { setActive(i); setProgress(0); }}
                    className={clsx(
                      "relative shrink-0 w-10 h-10 rounded-xl flex items-center justify-center transition-all duration-300 border",
                      isActive
                        ? `bg-gradient-to-br from-indigo-500 to-fuchsia-600 border-transparent ${accent.glow}`
                        : "bg-indigo-500/[0.04] border-indigo-500/10 hover:border-indigo-500/25"
                    )}
                    title={s.title}
                  >
                    <Icon className={clsx("w-4 h-4", isActive ? "text-white" : ac.text)} strokeWidth={1.75} />
                    {isActive && (
                      <span className="absolute -top-1 -right-1 text-[9px] font-bold bg-white text-indigo-700 rounded-full w-4 h-4 flex items-center justify-center">
                        {s.id}
                      </span>
                    )}
                  </button>
                  {i < STAGES.length - 1 && (
                    <div className={clsx(
                      "h-px w-6 sm:w-8 transition-colors duration-300",
                      i < active ? "bg-indigo-400/40" : "bg-indigo-500/10"
                    )} />
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Footer */}
      <p className="text-[10px] text-indigo-300/25 text-center font-medium pt-2">
        Every step persists evidence — no analyst action is lost. The architecture is documented in
        <span className="text-indigo-300/40 font-mono mx-1">docs/ReconWare-Documentation.md</span>.
      </p>
    </div>
  );
}
