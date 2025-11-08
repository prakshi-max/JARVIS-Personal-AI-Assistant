from skills import (
    system_control,
    app_launcher,
    web_search,
    timer,
    weather,
    sys_info,
    knowledge,
    news,
    on_this_day,
    trending,
    llm_fallback
)

def parse_intent(text: str):
    text = text.lower()

    if "open" in text and "chrome" in text:
        return {"action": "open_app", "app": "chrome"}

    if "your name" in text:
        return {"action": "answer", "text": "My name is Jarvis."}

    return {"action": "answer", "text": "I am not sure yet, learning!"}


def parse_intent(text: str):
    handlers = [
        system_control.handle_system_command,
        app_launcher.handle_app_command,
        web_search.handle_web_command,
        timer.handle_timer_command,
        weather.handle_weather_command,
        sys_info.handle_sys_command,
        knowledge.handle_knowledge_command,
        news.handle_news_command,
        on_this_day.handle_on_this_day_command,
        trending.handle_trending_command,
        llm_fallback.handle_fallback_command
    ]

    for handler in handlers:
        response = handler(text)
        if response:
            return response

    return "I heard you but don't know how to handle that yet."
