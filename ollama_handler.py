import subprocess
import json

def query_ollama(prompt: str, model="llama3.2"):
    cmd = ["ollama", "run", model]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    out, _ = proc.communicate(prompt.encode("utf-8"))
    return out.decode("utf-8").strip()

def ask_ollama(prompt):
    try:
        result = subprocess.run(
            [
                r"C:\Users\ns448\AppData\Local\Programs\Ollama\ollama.exe",
                "run", "llama3.2", prompt
            ],
            capture_output=True,
            text=True
        )
        return result.stdout.strip()
    except Exception as e:
        return f"Error: {e}"

def run_ollama_chat(prompt):
    return ask_ollama(prompt)
    
