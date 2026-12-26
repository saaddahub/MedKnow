"""Turn speech into text with a ready-made tool. We do not train this part.

The recording is sent to Google's free speech service, so it needs internet.
"""
import speech_recognition as sr

LANGUAGES = {"Urdu": "ur-PK", "English": "en-US"}


def speech_to_text(wav_file, language="Urdu"):
    """Returns the words, or "" if nothing was understood. No internet raises sr.RequestError."""
    recognizer = sr.Recognizer()
    with sr.AudioFile(wav_file) as source:
        recording = recognizer.record(source, duration=20)
    try:
        return recognizer.recognize_google(recording, language=LANGUAGES[language])
    except sr.UnknownValueError:
        return ""
