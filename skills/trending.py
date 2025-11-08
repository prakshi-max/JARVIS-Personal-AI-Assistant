# skills/trending.py
import requests

def handle_trending_command(text: str):
    if "trending" in text or "what's hot" in text.lower():
        try:
            res = requests.get("https://trends.google.com/trends/hottrends/visualize/internal/data").json()
            topics = [item for sublist in res["united_states"] for item in sublist[:5]]
            return "Here are some trending topics:\n" + "\n".join(f"- {t}" for t in topics[:5])
        except Exception as e:
            return f"Couldn't fetch trending topics: {e}"
    return None
