import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis,
  Tooltip, ResponsiveContainer, Legend,
} from "recharts";
import { getFindings, getReports, type Findings, type Analysis } from "../lib/api";
import VerdictBadge from "../components/VerdictBadge";
import { Activity, ShieldAlert, ShieldCheck, Microscope } from "lucide-react";

const COLORS = { malicious: "#f87171", benign: "#34d399" };

export default function Dashboard() {
  const [findings, setFindings] = useState<Findings | null>(null);
  const [recent, setRecent] = useState<Analysis[]>([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    Promise.all([getFindings(), getReports(1, 8)])
      .then(([f, r]) => {
        setFindings(f);
        setRecent(r.analyses);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64 text-indigo-400/50 text-sm">
        Loading...
      </div>
    );
  }

  const pieData = findings
    ? [
        { name: "Malicious", value: findings.malicious },
        { name: "Benign", value: findings.benign },
      ]
    : [];

  const barData = recent.slice(0, 6).map((a) => ({
    name: (a.filename || a.file_id).slice(0, 12),
    confidence: Math.round(a.confidence * 100),
    verdict: a.verdict,
  }));

  return (
    <div className="p-4 sm:p-6 space-y-4 sm:space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-xl sm:text-2xl font-bold text-white">Dashboard</h1>
        <p className="text-xs text-indigo-300/40 mt-1 font-medium">Binary analysis overview</p>
      </div>

      {/* Stat cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        <StatCard
          icon={<Activity className="w-5 h-5 text-indigo-400" />}
          label="Total Analyses"
          value={findings?.total_analyses ?? 0}
          onClick={() => navigate("/reports")}
        />
        <StatCard
          icon={<ShieldAlert className="w-5 h-5 text-red-400" />}
          label="Malicious"
          value={findings?.malicious ?? 0}
          sub={`${((findings?.malicious_rate ?? 0) * 100).toFixed(1)}% of total`}
          color="text-red-400"
          onClick={() => navigate("/reports?verdict=malicious")}
          accentClass="from-red-500/10 to-transparent"
        />
        <StatCard
          icon={<ShieldCheck className="w-5 h-5 text-emerald-400" />}
          label="Benign"
          value={findings?.benign ?? 0}
          color="text-emerald-400"
          onClick={() => navigate("/reports?verdict=benign")}
          accentClass="from-emerald-500/10 to-transparent"
        />
        <StatCard
          icon={<Microscope className="w-5 h-5 text-fuchsia-400" />}
          label="Deep Dives"
          value={findings?.deep_dives_count ?? 0}
          sub={`This week: ${findings?.week_total ?? 0}`}
          color="text-fuchsia-400"
          onClick={() => navigate("/reports")}
          accentClass="from-fuchsia-500/10 to-transparent"
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-3 sm:gap-4">
        {/* Pie */}
        <div className="card">
          <h2 className="text-sm font-semibold text-gray-200 mb-4">Verdict Distribution</h2>
          <ResponsiveContainer width="100%" height={200}>
            <PieChart>
              <Pie data={pieData} cx="50%" cy="50%" innerRadius={55} outerRadius={85} dataKey="value" strokeWidth={0}>
                {pieData.map((entry) => (
                  <Cell key={entry.name} fill={COLORS[entry.name.toLowerCase() as keyof typeof COLORS]} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{
                  background: "rgba(15, 23, 42, 0.9)",
                  border: "1px solid rgba(99, 102, 241, 0.15)",
                  borderRadius: 12,
                  backdropFilter: "blur(12px)",
                }}
                labelStyle={{ color: "#e5e7eb" }}
              />
              <Legend formatter={(v) => <span className="text-xs text-gray-400">{v}</span>} />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Bar */}
        <div className="card">
          <h2 className="text-sm font-semibold text-gray-200 mb-4">Recent Confidence Scores</h2>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={barData}>
              <XAxis dataKey="name" tick={{ fontSize: 10, fill: "#6366f1", opacity: 0.5 }} axisLine={false} tickLine={false} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 10, fill: "#6366f1", opacity: 0.5 }} unit="%" axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{
                  background: "rgba(15, 23, 42, 0.9)",
                  border: "1px solid rgba(99, 102, 241, 0.15)",
                  borderRadius: 12,
                  backdropFilter: "blur(12px)",
                }}
                formatter={(v) => [`${v}%`, "Confidence"]}
              />
              <Bar dataKey="confidence" radius={[6, 6, 0, 0]}>
                {barData.map((entry, i) => (
                  <Cell key={i} fill={entry.verdict === "malicious" ? "#f87171" : "#34d399"} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Recent analyses table */}
      <div className="card">
        <h2 className="text-sm font-semibold text-gray-200 mb-4">Recent Analyses</h2>
        {recent.length === 0 ? (
          <p className="text-sm text-gray-500">No analyses yet. Upload a binary to get started.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-indigo-500/[0.08] text-indigo-300/40">
                  <th className="text-left py-3 pr-4 font-medium">File</th>
                  <th className="text-left py-3 pr-4 font-medium">Verdict</th>
                  <th className="text-left py-3 pr-4 font-medium">Confidence</th>
                  <th className="text-left py-3 pr-4 font-medium">Date</th>
                </tr>
              </thead>
              <tbody>
                {recent.map((a) => (
                  <tr
                    key={a.id}
                    className="border-b border-indigo-500/[0.05] table-row-hover"
                    onClick={() => navigate(`/analysis/${a.id}`)}
                  >
                    <td className="py-3 pr-4 font-mono text-gray-300 max-w-[180px] truncate text-[11px]">
                      {a.filename || a.file_id.slice(0, 16) + "..."}
                    </td>
                    <td className="py-3 pr-4">
                      <VerdictBadge verdict={a.verdict} />
                    </td>
                    <td className="py-3 pr-4 text-gray-400">
                      {(a.confidence * 100).toFixed(1)}%
                    </td>
                    <td className="py-3 pr-4 text-indigo-300/30">
                      {new Date(a.created_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

function StatCard({
  icon, label, value, sub, color = "text-white", onClick, accentClass,
}: {
  icon: React.ReactNode;
  label: string;
  value: number;
  sub?: string;
  color?: string;
  onClick?: () => void;
  accentClass?: string;
}) {
  return (
    <div className="stat-card overflow-hidden" onClick={onClick}>
      {accentClass && (
        <div className={`absolute inset-0 bg-gradient-to-br ${accentClass} pointer-events-none rounded-2xl`} />
      )}
      <div className="relative z-10">
        <div className="flex items-center justify-between mb-2 sm:mb-3 gap-2">
          <span className="text-[10px] sm:text-[11px] text-indigo-300/40 font-medium uppercase tracking-wider truncate">{label}</span>
          <span className="shrink-0">{icon}</span>
        </div>
        <span className={`text-xl sm:text-2xl font-bold ${color}`}>{value.toLocaleString()}</span>
        {sub && <span className="block text-[10px] text-indigo-300/25 mt-1 truncate">{sub}</span>}
      </div>
    </div>
  );
}
