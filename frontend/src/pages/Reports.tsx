import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { getReports, type Analysis } from "../lib/api";
import VerdictBadge from "../components/VerdictBadge";
import { ChevronLeft, ChevronRight, Filter } from "lucide-react";

export default function Reports() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [analyses, setAnalyses] = useState<Analysis[]>([]);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [verdict, setVerdict] = useState<string>(searchParams.get("verdict") || "");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    getReports(page, 15, verdict || undefined).then((data) => {
      setAnalyses(data.analyses);
      setTotalPages(data.pages);
      setTotal(data.total);
      setLoading(false);
    });
  }, [page, verdict]);

  return (
    <div className="p-6 space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Reports</h1>
          <p className="text-xs text-indigo-300/40 mt-1 font-medium">{total} total analyses</p>
        </div>

        {/* Filter */}
        <div className="flex items-center gap-2.5">
          <Filter className="w-4 h-4 text-indigo-400/40" />
          <select
            className="input w-auto text-xs !py-2 !px-3"
            value={verdict}
            onChange={(e) => { setVerdict(e.target.value); setPage(1); }}
          >
            <option value="">All verdicts</option>
            <option value="malicious">Malicious</option>
            <option value="benign">Benign</option>
          </select>
        </div>
      </div>

      {/* Table */}
      <div className="card overflow-hidden">
        {loading ? (
          <div className="py-16 text-center text-sm text-indigo-400/30">Loading...</div>
        ) : analyses.length === 0 ? (
          <div className="py-16 text-center text-sm text-gray-500">
            No analyses found. Upload a binary to get started.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-indigo-500/[0.08] text-indigo-300/40 text-left">
                  <th className="py-3 pr-4 font-medium">File</th>
                  <th className="py-3 pr-4 font-medium">SHA-256</th>
                  <th className="py-3 pr-4 font-medium">Verdict</th>
                  <th className="py-3 pr-4 font-medium">Confidence</th>
                  <th className="py-3 pr-4 font-medium">Date</th>
                  <th className="py-3 font-medium" />
                </tr>
              </thead>
              <tbody>
                {analyses.map((a) => (
                  <tr
                    key={a.id}
                    className="border-b border-indigo-500/[0.05] table-row-hover"
                    onClick={() => navigate(`/analysis/${a.id}`)}
                  >
                    <td className="py-3 pr-4 text-gray-300 max-w-[160px] truncate font-mono text-[11px]">
                      {a.filename || "—"}
                    </td>
                    <td className="py-3 pr-4 text-indigo-300/25 font-mono text-[11px]">
                      {a.file_id?.slice(0, 12)}...
                    </td>
                    <td className="py-3 pr-4">
                      <VerdictBadge verdict={a.verdict} />
                    </td>
                    <td className="py-3 pr-4">
                      <div className="flex items-center gap-2">
                        <div className="w-16 bg-indigo-950/50 rounded-full h-1.5">
                          <div
                            className={`h-1.5 rounded-full ${a.verdict === "malicious" ? "bg-red-500" : "bg-emerald-500"}`}
                            style={{ width: `${a.confidence * 100}%` }}
                          />
                        </div>
                        <span className="text-gray-400">{(a.confidence * 100).toFixed(0)}%</span>
                      </div>
                    </td>
                    <td className="py-3 pr-4 text-indigo-300/25">
                      {new Date(a.created_at).toLocaleDateString()}
                    </td>
                    <td className="py-3 text-indigo-400/40 text-right pr-1">&rarr;</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-3">
          <button
            className="btn-ghost flex items-center gap-1 text-xs !px-3 !py-2"
            disabled={page === 1}
            onClick={() => setPage((p) => p - 1)}
          >
            <ChevronLeft className="w-3.5 h-3.5" /> Prev
          </button>
          <span className="text-xs text-indigo-300/30">
            Page {page} of {totalPages}
          </span>
          <button
            className="btn-ghost flex items-center gap-1 text-xs !px-3 !py-2"
            disabled={page === totalPages}
            onClick={() => setPage((p) => p + 1)}
          >
            Next <ChevronRight className="w-3.5 h-3.5" />
          </button>
        </div>
      )}
    </div>
  );
}
