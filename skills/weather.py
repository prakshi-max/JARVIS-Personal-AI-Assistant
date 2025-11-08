# skills/weather.py
import requests

API_KEY = "8d782359848ba8fe453f4bb91c4239ee"

def handle_weather_command(text: str):
    text = text.lower()
    if "weather" in text:
        city = "Delhi"  # default
        words = text.split()
        if "in" in words:
            city = words[words.index("in") + 1]
        url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={API_KEY}&units=metric"
        try:
            res = requests.get(url).json()
            if res["cod"] == 200:
                temp = res["main"]["temp"]
                desc = res["weather"][0]["description"]
                return f"The weather in {city.capitalize()} is {desc} with {temp}°C temperature."
            else:
                return f"Couldn't find weather info for {city}"
        except Exception as e:
            return f"Error getting weather: {e}"
    return None
