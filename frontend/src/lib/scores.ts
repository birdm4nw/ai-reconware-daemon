/**
 * Score interpretation helpers.
 *
 * The 3 CNN models emit a probability that the sample is malicious in [0, 1].
 * The ensemble averages them and applies a 0.5 threshold for the final verdict.
 * Confidence in the verdict = ensemble_score (if malicious) or 1 - ensemble_score
 * (if benign).
 */

export type ModelLean = {
  label: string;
  /** Tailwind text color class for the score number / chip text */
  textCls: string;
  /** Tailwind bg color class for the progress bar fill */
  barCls: string;
  /** Tailwind bg color class for the chip background */
  chipCls: string;
};

/**
 * Map a malicious-probability score in [0, 1] to a 4-tier interpretation:
 *   < 0.25         strongly benign       (emerald)
 *   0.25 - 0.50    leans benign          (emerald, softer)
 *   0.50 - 0.75    leans malicious       (rose, softer)
 *   >= 0.75        strongly malicious    (rose)
 */
export function modelLean(score: number): ModelLean {
  if (score < 0.25)
    return {
      label: "strongly benign",
      textCls: "text-emerald-400",
      barCls: "bg-emerald-500",
      chipCls: "bg-emerald-500/10 text-emerald-300 border-emerald-500/20",
    };
  if (score < 0.5)
    return {
      label: "leans benign",
      textCls: "text-emerald-300",
      barCls: "bg-emerald-500/60",
      chipCls: "bg-emerald-500/[0.06] text-emerald-300/80 border-emerald-500/15",
    };
  if (score < 0.75)
    return {
      label: "leans malicious",
      textCls: "text-rose-300",
      barCls: "bg-rose-500/60",
      chipCls: "bg-rose-500/[0.06] text-rose-300/80 border-rose-500/15",
    };
  return {
    label: "strongly malicious",
    textCls: "text-rose-400",
    barCls: "bg-rose-500",
    chipCls: "bg-rose-500/10 text-rose-300 border-rose-500/20",
  };
}

/**
 * Given the verdict + confidence the backend returned, compute the underlying
 * ensemble malicious probability (so we can display "X% malicious probability"
 * alongside the confidence in the verdict).
 *
 * If the backend returns ensembleScore directly, prefer that.
 */
export function maliciousProbability(opts: {
  verdict: "malicious" | "benign";
  confidence: number;
  ensembleScore?: number;
}): number {
  if (typeof opts.ensembleScore === "number") return opts.ensembleScore;
  return opts.verdict === "malicious" ? opts.confidence : 1 - opts.confidence;
}
