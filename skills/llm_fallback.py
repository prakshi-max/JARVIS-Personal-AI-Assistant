# skills/llm_fallback.py
import subprocess
import json

def ask_llama(prompt: str) -> str:
    try:
        # Run Ollama command
        result = subprocess.run(
            ["ollama", "run", "llama3.2", prompt],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        if result.returncode == 0:
            output = result.stdout.strip()
            return output
        else:
            return f"[LLM Error] {result.stderr}"
    except Exception as e:
        return f"[LLM Exception] {e}"

def handle_fallback_command(text: str):
    if text and len(text.strip()) > 0:
        return ask_llama(text)
    return None
