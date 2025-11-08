# skills/app_launcher.py
import os
import subprocess
import platform

def handle_app_command(text: str):
    text = text.lower()
    system = platform.system()

    apps = {
        "notepad": "notepad" if system == "Windows" else "gedit",
        "calculator": "calc" if system == "Windows" else "gnome-calculator",
        "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe" if system == "Windows" else "google-chrome",
        "vs code": r"C:\Users\YourUser\AppData\Local\Programs\Microsoft VS Code\Code.exe" if system == "Windows" else "code",
        "file explorer": "explorer" if system == "Windows" else "nautilus",
    }

    for app, path in apps.items():
        if app in text:
            try:
                if system == "Windows":
                    os.startfile(path)
                else:
                    subprocess.Popen([path])
                return f"Opening {app}"
            except Exception as e:
                return f"Failed to open {app}: {e}"

    return None  # No match found
