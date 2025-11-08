import json
import os

MEMORY_FILE = "jarvis_memory.json"

def load_memory():
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "r") as f:
            return json.load(f)
    return {}

def save_memory(data):
    with open(MEMORY_FILE, "w") as f:
        json.dump(data, f, indent=2)

def remember(key, value):
    mem = load_memory()
    mem[key] = value
    save_memory(mem)

def recall(key, default=None):
    mem = load_memory()
    return mem.get(key, default)
