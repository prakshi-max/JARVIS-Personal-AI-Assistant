# skills/news.py
import requests

NEWS_API_KEY = "3b0215c758ad4a979db389352e6eb86a"  # Get free key from https://newsapi.org

def handle_news_command(text: str):
    text = text.lower()
    if "news" in text or "headlines" in text:
        try:
            url = f"https://newsapi.org/v2/top-headlines?country=in&apiKey={NEWS_API_KEY}"
            res = requests.get(url).json()

            if res["status"] == "ok":
                headlines = [article["title"] for article in res["articles"][:5]]
                return "Here are the top headlines:\n" + "\n".join(f"- {h}" for h in headlines)
            else:
                return "Couldn't fetch the news right now."
        except Exception as e:
            return f"Error fetching news: {e}"
    return None
