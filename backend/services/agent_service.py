"""
Agent Service — triggers the deep-dive AI agent and returns structured results.
Runs the agent as a subprocess to isolate heavy imports from Flask workers.
"""
import json
import subprocess
import sys
import tempfile
import os
from pathlib import Path

ROOT = Path(__file__).parent.parent.parent


def run_deep_dive(file_bytes: bytes, filename: str) -> dict:
    """
    Write binary to temp file, invoke agent/agent.py, return parsed JSON result.
    """
    with tempfile.NamedTemporaryFile(suffix=f"_{filename}", delete=False) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name

    try:
        result = subprocess.run(
            [sys.executable, str(ROOT / "agent" / "agent.py"), "--input", tmp_path, "--json"],
            capture_output=True,
            text=True,
            timeout=180,  # VT lookup + LLM synthesis can take ~10–60s combined
            cwd=str(ROOT),
        )
        if result.returncode != 0:
            return {"error": result.stderr[:500], "agent_summary": "Agent execution failed."}
        return json.loads(result.stdout)
    except subprocess.TimeoutExpired:
        return {"error": "Agent timed out", "agent_summary": "Analysis timed out after 180s."}
    except json.JSONDecodeError as e:
        return {"error": f"Invalid JSON from agent: {e}", "agent_summary": "Parsing error."}
    finally:
        os.unlink(tmp_path)
