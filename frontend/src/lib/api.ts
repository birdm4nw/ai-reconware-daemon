import axios from "axios";

const api = axios.create({
  baseURL: "/api",
  timeout: 120_000,
});

// Attach JWT token to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("reconware_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Redirect to login on 401
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401 && !err.config.url?.includes("/auth/")) {
      localStorage.removeItem("reconware_token");
      localStorage.removeItem("reconware_user");
      window.location.href = "/login";
    }
    return Promise.reject(err);
  }
);

export interface BinaryFile {
  id: string;
  filename: string;
  sha256: string;
  file_size: number;
  blob_url: string;
  provenance: string;
  analyst_notes: string;
  submitted_at: string;
}

export interface ModelScores {
  CustomCNN: number;
  ResNet50: number;
  EfficientNetB0: number;
}

export interface Analysis {
  id: string;
  file_id: string;
  verdict: "malicious" | "benign";
  confidence: number;
  ensemble_score: number;
  model_scores: ModelScores;
  created_at: string;
  filename?: string;
}

export interface DeepDive {
  id: string;
  analysis_id: string;
  strings_found: string[];
  yara_matches: YaraMatch[];
  entropy: number;
  file_type: string;
  imports_found: string[];
  virustotal_data?: VirusTotalData | null;
  agent_summary: string;
  impact_assessment: string;
  created_at: string;
}

export interface VirusTotalData {
  available: boolean;
  reason?: string;
  permalink?: string;
  verdict?: "malicious" | "suspicious" | "clean" | "unknown";
  detection_ratio?: string;
  total_engines?: number;
  family?: string | null;
  first_seen?: string | null;
  last_analysis?: string | null;
  tags?: string[];
  top_flagged_engines?: Array<{ engine: string; category: string; result: string }>;
  reputation?: number | null;
  stats?: {
    malicious: number;
    suspicious: number;
    harmless: number;
    undetected: number;
    timeout: number;
  };
}

export interface YaraMatch {
  rule: string;
  description: string;
  matched_patterns: string[];
}

export interface Findings {
  total_analyses: number;
  malicious: number;
  benign: number;
  malicious_rate: number;
  week_total: number;
  week_malicious: number;
  avg_confidence: number;
  deep_dives_count: number;
}

export interface ReportsResponse {
  analyses: Analysis[];
  total: number;
  page: number;
  pages: number;
}

// File upload
export async function uploadFile(
  file: File,
  provenance: string,
  analystNotes: string
): Promise<{ file_id: string; file: BinaryFile }> {
  const form = new FormData();
  form.append("file", file);
  form.append("provenance", provenance);
  form.append("analyst_notes", analystNotes);
  const { data } = await api.post("/upload", form);
  return data;
}

// Run ML analysis
export async function analyzeFile(fileId: string): Promise<{ analysis_id: string; analysis: Analysis; file: BinaryFile }> {
  const { data } = await api.post(`/analyze/${fileId}`);
  return data;
}

// Run deep dive
export async function runDeepDive(analysisId: string): Promise<{ deep_dive_id: string; deep_dive: DeepDive }> {
  const { data } = await api.post(`/deepdive/${analysisId}`);
  return data;
}

// Get single analysis
export async function getAnalysis(analysisId: string): Promise<{ analysis: Analysis; file: BinaryFile; deep_dives: DeepDive[] }> {
  const { data } = await api.get(`/analysis/${analysisId}`);
  return data;
}

// List reports
export async function getReports(page = 1, perPage = 20, verdict?: string): Promise<ReportsResponse> {
  const params: Record<string, unknown> = { page, per_page: perPage };
  if (verdict) params.verdict = verdict;
  const { data } = await api.get("/reports", { params });
  return data;
}

// Get findings/stats
export async function getFindings(): Promise<Findings> {
  const { data } = await api.get("/findings");
  return data;
}

// Auth — two-step flow
export interface PreAuthResponse {
  pre_auth_token: string;
  username: string;
}

export interface LoginResponse {
  token: string;
  user: { id: string; username: string };
}

export async function verifyCredentials(username: string, password: string): Promise<PreAuthResponse> {
  const { data } = await api.post("/auth/credentials", { username, password });
  return data;
}

export async function verifyTotp(pre_auth_token: string, totp_code: string): Promise<LoginResponse> {
  const { data } = await api.post("/auth/totp", { pre_auth_token, totp_code });
  localStorage.setItem("reconware_token", data.token);
  localStorage.setItem("reconware_user", JSON.stringify(data.user));
  return data;
}

export function logout() {
  localStorage.removeItem("reconware_token");
  localStorage.removeItem("reconware_user");
  window.location.href = "/login";
}

export function getStoredUser(): { id: string; username: string } | null {
  const raw = localStorage.getItem("reconware_user");
  if (!raw) return null;
  try { return JSON.parse(raw); } catch { return null; }
}

export function isAuthenticated(): boolean {
  return !!localStorage.getItem("reconware_token");
}

export default api;
