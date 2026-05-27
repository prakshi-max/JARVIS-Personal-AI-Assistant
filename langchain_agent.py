# langchain_agent.py — compatible with latest langchain_ollama
import json
import re
from langchain_ollama import OllamaLLM
from langdetect import detect

# simple conversation memory
history_messages = []

def detect_lang_simple(text: str) -> str:
    try:
        lang = detect(text)
        return "hi" if lang == "hi" else "en"
    except:
        return "en"

# -------------------------
# LOAD MODELS (NO OPTIONS)
# -------------------------
def load_llm(model_name="llama3.2"):
    try:
        print("[LLM] Loading model:", model_name)
        return OllamaLLM(model=model_name)   # ← NO OPTIONS ALLOWED
    except Exception as e:
        print("[LLM] Failed:", e)
        return None

reason_model = load_llm("llama3.2")
chat_model   = load_llm("mistral")      # backup chat brain

# -------------------------
# JSON extraction
# -------------------------
def extract_first_json(text: str):
    if not text:
        return None
    start = text.find("{")
    if start == -1:
        return None

    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[start:i+1]
    return None

def clean_text_answer(text: str):
    t = re.sub(r'^\s*Answer:\s*', '', text, flags=re.IGNORECASE)
    t = re.sub(r'\{.*\}$', '', t, flags=re.DOTALL).strip()
    return t

# -------------------------
# MAIN AGENT
# -------------------------
def run_agent(user_text: str, active_app: str = "", lang_hint: str = ""):
    global history_messages

    if not lang_hint:
        lang_hint = detect_lang_simple(user_text)

    # decision prompt
    decision_prompt = f"""
You are Jarvis. Extract ONLY a single JSON action.

User language: {lang_hint}
Active app: {active_app}

User said: {user_text}

Valid actions:
{{
  "action": "open_app",
  "target": "chrome"
}}
{{
  "action": "type_text",
  "text": "some text"
}}
{{
  "action": "copy_text"
}}
{{
  "action": "search_web",
  "query": "..."
}}
{{
  "action": "answer",
  "text": "short answer"
}}

Return ONLY JSON. No extra text.
"""

    try:
        decision_raw = reason_model.invoke(decision_prompt)
    except Exception as e:
        print("[Agent Decision Error]:", e)
        decision_raw = ""

    j = extract_first_json(decision_raw)

    if j:
        try:
            action_data = json.loads(j)
            reply_text = action_data.get("text", "")
            return reply_text, action_data
        except:
            pass

    # fallback → natural chat
    chat_prompt = f"""
You are Jarvis. Reply naturally in {lang_hint}.

History:
{history_messages}

User: {user_text}
"""

    try:
        reply = chat_model.invoke(chat_prompt)
        reply = clean_text_answer(reply)
    except:
        reply = "Sorry, I had an error."

    history_messages.append(f"User: {user_text}")
    history_messages.append(f"Jarvis: {reply}")

    return reply, { "action": "answer", "text": reply }
