"""
ReconWare — Deep Dive Agent
Performs static analysis on a binary file and generates an LLM-powered summary.

Usage:
  python agent/agent.py --input sample.exe --json
  python agent/agent.py --input sample.exe
"""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from agent.tools.binary_strings import analyze_strings
from agent.tools.file_info import get_file_info
from agent.tools.yara_scan import scan as yara_scan
from agent.tools.virustotal import lookup_by_hash as vt_lookup

OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2:3b")
SYSTEM_PROMPT_PATH = ROOT / "agent" / "prompts" / "system_prompt.txt"


def call_ollama(prompt: str) -> str:
    """Call local Ollama API. Returns model response text."""
    import requests
    system_prompt = SYSTEM_PROMPT_PATH.read_text()
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "format": "json",
    }
    try:
        resp = requests.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json=payload,
            timeout=90,
        )
        resp.raise_for_status()
        return resp.json()["message"]["content"]
    except Exception as e:
        return json.dumps({
            "agent_summary": f"LLM unavailable: {e}. Static analysis results available above.",
            "risk_level": "UNKNOWN",
            "impact_assessment": "Manual review required.",
            "key_indicators": [],
            "recommendations": ["Review static analysis data manually."],
        })


def _format_vt_for_prompt(vt: dict) -> str:
    if not vt.get("available"):
        return f"VirusTotal lookup unavailable — {vt.get('reason', 'unknown reason')}.\n" \
               f"This means the file is not in VT's database, which can indicate a NOVEL " \
               f"sample (e.g., freshly compiled, internal tooling, or zero-day)."
    return (
        f"VirusTotal verdict: {vt['verdict'].upper()}\n"
        f"Detection ratio: {vt['detection_ratio']} engines\n"
        f"Threat family: {vt.get('family') or 'not classified'}\n"
        f"First seen on VT: {vt.get('first_seen', 'unknown')}\n"
        f"Last analyzed: {vt.get('last_analysis', 'unknown')}\n"
        f"VT community tags: {', '.join(vt.get('tags', [])[:10]) or 'none'}\n"
        f"Sample of flagged engines: "
        f"{', '.join([e['engine'] for e in vt.get('top_flagged_engines', [])]) or 'none'}"
    )


def build_analysis_prompt(static_results: dict) -> str:
    return f"""
Analyze the following static analysis results for a binary file and provide your assessment.

=== FILE INFO ===
{json.dumps(static_results['file_info'], indent=2)}

=== STRING ANALYSIS ===
Entropy: {static_results['string_analysis']['entropy']} — {static_results['string_analysis']['entropy_note']}
Total strings found: {static_results['string_analysis']['total_strings']}
Suspicious strings (sample):
{json.dumps(static_results['string_analysis']['suspicious_strings'][:20], indent=2)}

=== YARA MATCHES ===
{json.dumps(static_results['yara_matches'], indent=2)}

=== VIRUSTOTAL THREAT INTELLIGENCE ===
{_format_vt_for_prompt(static_results['virustotal'])}

Based on the above, provide your malware analysis assessment in JSON format.
When ML classification, static heuristics, and VirusTotal disagree, explicitly
discuss the discrepancy in your summary and weight industry consensus (VT)
appropriately.
"""


def run_analysis(binary_path: str) -> dict:
    """Full deep-dive analysis pipeline."""
    file_bytes = Path(binary_path).read_bytes()
    filename = Path(binary_path).name

    # Static analysis tools
    file_info = get_file_info(file_bytes, filename)
    string_analysis = analyze_strings(file_bytes)
    yara_matches = yara_scan(file_bytes)

    # VirusTotal threat-intel lookup (hash-only — never uploads)
    sha256 = file_info["hashes"]["sha256"]
    virustotal = vt_lookup(sha256)

    static_results = {
        "file_info": file_info,
        "string_analysis": string_analysis,
        "yara_matches": yara_matches,
        "virustotal": virustotal,
    }

    # LLM synthesis (now receives VT context too)
    prompt = build_analysis_prompt(static_results)
    llm_response_raw = call_ollama(prompt)

    try:
        llm_result = json.loads(llm_response_raw)
    except json.JSONDecodeError:
        llm_result = {
            "agent_summary": llm_response_raw[:500],
            "risk_level": "UNKNOWN",
            "impact_assessment": "",
            "key_indicators": [],
            "recommendations": [],
        }

    # Merge everything
    return {
        "file_type": file_info["file_type"],
        "entropy": string_analysis["entropy"],
        "strings_found": string_analysis["suspicious_strings"],
        "yara_matches": yara_matches,
        "imports_found": file_info["imports_found"],
        "hashes": file_info["hashes"],
        "virustotal_data": virustotal,
        "agent_summary": llm_result.get("agent_summary", ""),
        "risk_level": llm_result.get("risk_level", "UNKNOWN"),
        "impact_assessment": llm_result.get("impact_assessment", ""),
        "key_indicators": llm_result.get("key_indicators", []),
        "recommendations": llm_result.get("recommendations", []),
    }


def main():
    parser = argparse.ArgumentParser(description="ReconWare Deep Dive Agent")
    parser.add_argument("--input", required=True, help="Path to binary file")
    parser.add_argument("--json", action="store_true", help="Output as JSON (for programmatic use)")
    args = parser.parse_args()

    result = run_analysis(args.input)

    if args.json:
        print(json.dumps(result))
    else:
        print(f"\n{'='*60}")
        print(f"ReconWare Deep Dive — {result['file_type']}")
        print('='*60)
        print(f"Entropy:    {result['entropy']} — {'HIGH' if result['entropy'] > 7 else 'normal'}")
        print(f"Risk Level: {result['risk_level']}")
        print(f"\nSummary:\n{result['agent_summary']}")
        print(f"\nImpact:\n{result['impact_assessment']}")
        if result['yara_matches']:
            print(f"\nYARA Matches:")
            for m in result['yara_matches']:
                print(f"  [{m['rule']}] {m['description']}")
        if result['key_indicators']:
            print(f"\nKey Indicators:")
            for ioc in result['key_indicators']:
                print(f"  - {ioc}")


if __name__ == "__main__":
    main()
