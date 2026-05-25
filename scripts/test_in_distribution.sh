#!/bin/bash
# ═══════════════════════════════════════════════════════════════════════════════
# In-distribution diagnostic test
#
# Pulls N random images from maldeb-dataset/Benign and maldeb-dataset/Malicious,
# uploads each to /api/upload-image (the diagnostic endpoint that skips the
# binary→image conversion), and tabulates predictions vs ground truth.
#
# Use this to confirm whether the 3-model ensemble actually works on
# in-distribution data (it should — they were trained on it).
#
# Usage:
#   ./scripts/test_in_distribution.sh                 # 5 of each class
#   N=10 ./scripts/test_in_distribution.sh            # 10 of each class
#   BACKEND=http://localhost:5001 ./scripts/test_in_distribution.sh
# ═══════════════════════════════════════════════════════════════════════════════
set -euo pipefail

BACKEND="${BACKEND:-http://localhost:5001}"
N="${N:-5}"
DATASET="/Users/davidf/Documents/uni_space/dieciSem/AI/ai-reconware-daemon/maldeb-dataset"
PY="/Users/davidf/Documents/uni_space/dieciSem/AI/ai-reconware-daemon/venv/bin/python"
ENV_FILE="/Users/davidf/Documents/uni_space/dieciSem/AI/ai-reconware-daemon/.env"

# Load BOT_* credentials from local .env
BOT_PASSWORD=$(grep "^BOT_PASSWORD=" "$ENV_FILE" | cut -d= -f2-)
BOT_TOTP_SECRET=$(grep "^BOT_TOTP_SECRET=" "$ENV_FILE" | cut -d= -f2-)

echo "▸ Authenticating to $BACKEND..."
TOTP=$("$PY" -c "import pyotp; print(pyotp.TOTP('$BOT_TOTP_SECRET').now())")
PRE_AUTH=$(curl -s "$BACKEND/api/auth/credentials" \
    -H "Content-Type: application/json" \
    -d "{\"username\":\"admin\",\"password\":\"$BOT_PASSWORD\"}" \
    | "$PY" -c "import sys,json; print(json.load(sys.stdin)['pre_auth_token'])")
JWT=$(curl -s "$BACKEND/api/auth/totp" \
    -H "Content-Type: application/json" \
    -d "{\"pre_auth_token\":\"$PRE_AUTH\",\"totp_code\":\"$TOTP\"}" \
    | "$PY" -c "import sys,json; print(json.load(sys.stdin)['token'])")
echo "  ✓ JWT acquired"
echo ""

# ── Helper: upload one image and print verdict line ──────────────────────────
predict_one() {
    local img="$1"
    local expected="$2"
    local resp
    resp=$(curl -s -X POST "$BACKEND/api/upload-image" \
        -H "Authorization: Bearer $JWT" \
        -F "file=@$img")
    "$PY" - <<PYEOF
import json, os, sys
expected = "$expected"
basename = os.path.basename("$img")[:20]
try:
    r = json.loads(${resp@Q})
    verdict = r["verdict"]
    conf = r["confidence"] * 100
    scores = r["model_scores"]
    correct = "✅" if verdict == expected else "❌"
    print(f"  {correct} {basename:<22} expected={expected:<9} got={verdict:<9} conf={conf:5.1f}%  "
          f"CNN={scores['CustomCNN']*100:5.1f}%  Eff={scores['EfficientNetB0']*100:5.1f}%  Res={scores['ResNet50']*100:5.1f}%")
except Exception as e:
    print(f"  ⚠ {basename:<22} ERROR: {e} — resp={${resp@Q}[:200]}")
PYEOF
}

echo "═══════════════════════════════════════════════════════════════════════════════"
echo "  In-distribution sanity check — $N benign + $N malicious"
echo "═══════════════════════════════════════════════════════════════════════════════"

echo ""
echo "▸ Benign samples (expected: benign):"
find "$DATASET/Benign" -name "*.png" | sort -R | head -"$N" | while read -r img; do
    predict_one "$img" "benign"
done

echo ""
echo "▸ Malicious samples (expected: malicious):"
find "$DATASET/Malicious" -name "*.png" | sort -R | head -"$N" | while read -r img; do
    predict_one "$img" "malicious"
done

echo ""
echo "═══════════════════════════════════════════════════════════════════════════════"
echo "  Interpretation:"
echo "  - If most benign → benign and most malicious → malicious → models work,"
echo "    out-of-distribution failure on Sysinternals is dataset bias."
echo "  - If models fail here too → CustomCNN (or any) is genuinely broken."
echo "═══════════════════════════════════════════════════════════════════════════════"
