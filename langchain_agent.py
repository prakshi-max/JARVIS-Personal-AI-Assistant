import json
import re
from langchain_ollama import OllamaLLM

# primary model = llama3.2
def load_model():
    try:
        print("[LLM] Using Ollama: llama3.2")
        return OllamaLLM(model="llama3.2", options={"num_ctx": 2048, "num_predict": 300})
    except:
        print("[LLM] llama3.2 failed. Switching to mistral")
        return OllamaLLM(model="mistral", options={"num_ctx": 2048, "num_predict": 300})

llm = load_model()

# extract JSON
def extract_json(text):
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except:
            return None
    return None

def run_agent(user_text: str, active_app: str = "", lang_hint: str = ""):
    prompt = f"""
You are an offline JARVIS running locally.
User language: {lang_hint}
Active app: {active_app}

User request:
{user_text}

You MUST respond in this format:

Answer: <natural language reply>
JSON: {{"action":"...", "text":"...", "target":"...", "query":"..."}}

Valid Actions:
- open_app
- type_text
- search_text
- search_web
- answer

If you are unsure, use:
{{"action":"answer","text":"I am not sure."}}
"""

    try:
        response = llm.invoke(prompt)
    except Exception as e:
        print("[Jarvis LLM Error]", e)
        return "LLM error", {"action": "answer", "text": "Error"}

    # extract JSON section
    json_block = extract_json(response)
    if json_block is None:
        json_block = {"action": "answer", "text": response}

    return response, json_block
