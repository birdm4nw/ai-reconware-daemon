import { AlertTriangle, CheckCircle } from "lucide-react";

interface Props {
  verdict: "malicious" | "benign";
  size?: "sm" | "lg";
}

export default function VerdictBadge({ verdict, size = "sm" }: Props) {
  const isMalicious = verdict === "malicious";
  const cls = isMalicious ? "badge-malicious" : "badge-benign";
  const Icon = isMalicious ? AlertTriangle : CheckCircle;
  const label = verdict.toUpperCase();

  if (size === "lg") {
    return (
      <span className={`${cls} text-base px-4 py-1.5`}>
        <Icon className="w-4 h-4" />
        {label}
      </span>
    );
  }

  return (
    <span className={cls}>
      <Icon className="w-3 h-3" />
      {label}
    </span>
  );
}
