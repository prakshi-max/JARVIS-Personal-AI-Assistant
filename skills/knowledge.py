# skills/knowledge.py
import wikipedia

# Set language to English
wikipedia.set_lang("en")

def handle_knowledge_command(text: str):
    keywords = ["who is", "what is", "tell me about", "history of", "explain"]
    if any(k in text.lower() for k in keywords):
        try:
            query = text
            for k in keywords:
                query = query.replace(k, "")
            query = query.strip()

            if not query:
                return "What topic should I search?"

            summary = wikipedia.summary(query, sentences=2)
            return summary
        except Exception as e:
            return f"I couldn't find information about that. Error: {e}"
    return None
