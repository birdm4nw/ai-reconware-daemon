import { useState, useRef, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Shield, Loader2, AlertCircle, KeyRound, ArrowLeft, User, Lock } from "lucide-react";
import { verifyCredentials, verifyTotp } from "../lib/api";

type Step = "credentials" | "totp";

export default function LoginPage() {
  const navigate = useNavigate();
  const [step, setStep] = useState<Step>("credentials");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [totpCode, setTotpCode] = useState("");
  const [preAuthToken, setPreAuthToken] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const totpInputRef = useRef<HTMLInputElement>(null);

  // Auto-focus TOTP input when step changes
  useEffect(() => {
    if (step === "totp") {
      setTimeout(() => totpInputRef.current?.focus(), 150);
    }
  }, [step]);

  const handleCredentials = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await verifyCredentials(username, password);
      setPreAuthToken(res.pre_auth_token);
      setDisplayName(res.username);
      setStep("totp");
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { error?: string } } })?.response?.data?.error ||
        "Connection error";
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  const handleTotp = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await verifyTotp(preAuthToken, totpCode);
      navigate("/");
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { error?: string } } })?.response?.data?.error ||
        "Connection error";
      setError(msg);
      setTotpCode("");
      // If session expired, go back to credentials
      if (msg.includes("expired") || msg.includes("Invalid session")) {
        setStep("credentials");
        setPreAuthToken("");
      }
    } finally {
      setLoading(false);
    }
  };

  const goBack = () => {
    setStep("credentials");
    setPreAuthToken("");
    setTotpCode("");
    setError("");
  };

  return (
    <div className="min-h-screen bg-[#020817] flex items-center justify-center px-4 bg-ambient">
      <div className="w-full max-w-sm space-y-8">
        {/* Logo */}
        <div className="text-center">
          <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-indigo-500 to-fuchsia-600 flex items-center justify-center mx-auto shadow-glow mb-4">
            <Shield className="text-white w-7 h-7" />
          </div>
          <h1 className="text-2xl font-bold text-white">RECONWARE</h1>
          <p className="text-xs text-indigo-300/40 mt-1 font-medium tracking-widest">
            MALWARE ANALYSIS PLATFORM
          </p>
        </div>

        {/* Step 1: Credentials */}
        {step === "credentials" && (
          <form onSubmit={handleCredentials} className="card space-y-5">
            <div className="text-center mb-2">
              <p className="text-sm text-gray-300 font-medium">Sign in</p>
              <p className="text-xs text-indigo-300/30 mt-0.5">Enter your credentials to continue</p>
            </div>

            <div>
              <label className="block text-xs text-indigo-300/40 mb-1.5 font-medium flex items-center gap-1.5">
                <User className="w-3 h-3" />
                Username
              </label>
              <input
                className="input"
                type="text"
                autoComplete="username"
                placeholder="your username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                autoFocus
                required
              />
            </div>

            <div>
              <label className="block text-xs text-indigo-300/40 mb-1.5 font-medium flex items-center gap-1.5">
                <Lock className="w-3 h-3" />
                Password
              </label>
              <input
                className="input"
                type="password"
                autoComplete="current-password"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>

            {error && <ErrorBanner message={error} />}

            <button
              type="submit"
              className="btn-primary w-full flex items-center justify-center gap-2"
              disabled={loading || !username || !password}
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
              {loading ? "Verifying..." : "Next"}
            </button>
          </form>
        )}

        {/* Step 2: TOTP */}
        {step === "totp" && (
          <form onSubmit={handleTotp} className="card space-y-5">
            <div className="text-center mb-2">
              <div className="w-10 h-10 rounded-full bg-indigo-500/15 flex items-center justify-center mx-auto mb-3">
                <KeyRound className="w-5 h-5 text-indigo-400" />
              </div>
              <p className="text-sm text-gray-300 font-medium">Two-factor authentication</p>
              <p className="text-xs text-indigo-300/30 mt-1">
                Enter the code from your authenticator app
              </p>
              <div className="flex items-center justify-center gap-2 mt-3">
                <div className="w-5 h-5 rounded-full bg-indigo-500/20 flex items-center justify-center">
                  <span className="text-[9px] font-bold text-indigo-300">
                    {displayName[0]?.toUpperCase()}
                  </span>
                </div>
                <span className="text-xs text-gray-400">{displayName}</span>
              </div>
            </div>

            <div>
              <input
                ref={totpInputRef}
                className="input text-center tracking-[0.4em] text-2xl font-bold py-4"
                type="text"
                inputMode="numeric"
                maxLength={6}
                placeholder="------"
                autoComplete="one-time-code"
                value={totpCode}
                onChange={(e) => setTotpCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
                required
              />
              <p className="text-[10px] text-indigo-300/20 text-center mt-2">
                Code expires every 30 seconds
              </p>
            </div>

            {error && <ErrorBanner message={error} />}

            <button
              type="submit"
              className="btn-primary w-full flex items-center justify-center gap-2"
              disabled={loading || totpCode.length < 6}
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
              {loading ? "Verifying..." : "Verify"}
            </button>

            <button
              type="button"
              onClick={goBack}
              className="w-full flex items-center justify-center gap-1.5 text-xs text-indigo-300/30 hover:text-indigo-300/60 transition-colors py-1"
            >
              <ArrowLeft className="w-3 h-3" />
              Sign in with a different account
            </button>
          </form>
        )}
      </div>
    </div>
  );
}

function ErrorBanner({ message }: { message: string }) {
  return (
    <div
      className="flex items-center gap-2 text-red-400 text-xs rounded-xl p-3"
      style={{
        background: "rgba(239, 68, 68, 0.08)",
        border: "1px solid rgba(239, 68, 68, 0.15)",
      }}
    >
      <AlertCircle className="w-3.5 h-3.5 shrink-0" />
      {message}
    </div>
  );
}
