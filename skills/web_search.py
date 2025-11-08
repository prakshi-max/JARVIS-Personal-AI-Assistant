# skills/web_search.py
import webbrowser

def handle_web_command(text: str):
    text = text.lower()

    if "search" in text or "google" in text:
        query = text.replace("search", "").replace("google", "").strip()
        if query:
            webbrowser.open(f"https://www.google.com/search?q={query}")
            return f"Searching Google for {query}"
        return "What should I search for?"

    if "youtube" in text:
        query = text.replace("youtube", "").replace("search", "").strip()
        if query:
            webbrowser.open(f"https://www.youtube.com/results?search_query={query}")
            return f"Searching YouTube for {query}"
        else:
            webbrowser.open("https://www.youtube.com")
            return "Opening YouTube"

    return None
