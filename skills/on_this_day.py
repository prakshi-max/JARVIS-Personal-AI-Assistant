# skills/on_this_day.py
import requests
from datetime import datetime

def handle_on_this_day_command(text: str):
    if "on this day" in text.lower():
        today = datetime.now()
        month = today.month
        day = today.day
        url = f"https://byabbe.se/on-this-day/{month}/{day}/events.json"

        try:
            res = requests.get(url).json()
            events = res["events"][:5]
            result = f"Here are some historical events on {day}/{month}:\n"
            for e in events:
                year = e["year"]
                desc = e["description"]
                result += f"- {year}: {desc}\n"
            return result
        except Exception as e:
            return f"Couldn't get historical events. Error: {e}"
    return None
