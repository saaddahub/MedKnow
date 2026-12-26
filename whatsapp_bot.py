"""The MedKnow WhatsApp bot. The README shows how to connect it to the Twilio sandbox.  Run:  python whatsapp_bot.py"""
import os
from io import BytesIO

import requests
import soundfile
import speech_recognition as sr
from flask import Flask, abort, request
from twilio.request_validator import RequestValidator
from twilio.twiml.messaging_response import MessagingResponse

from medknow import photo_model
from medknow.answer import make_report
from medknow.brain import MedKnow
from medknow.voice import speech_to_text

ACCOUNT = os.environ["TWILIO_ACCOUNT_SID"]
TOKEN = os.environ["TWILIO_AUTH_TOKEN"]
PUBLIC_URL = os.environ["PUBLIC_URL"].rstrip("/")   # the https address that ngrok gives you
LONGEST = 1500   # WhatsApp messages from Twilio stop at 1,600 characters

HELP = (
    "Send me a medicine name, a photo of the box, or a voice note in Urdu.\n"
    "دوا کا نام، ڈبے کی تصویر، یا اردو میں وائس نوٹ بھیجیں۔\n\n"
    "Voice notes are sent to Google to turn them into text. We do not keep them.\n"
    "وائس نوٹ کو لکھائی میں بدلنے کے لیے گوگل کو بھیجا جاتا ہے۔ ہم اسے محفوظ نہیں کرتے۔"
)
EMERGENCY = (
    "This may be an emergency. Go to the nearest hospital now, or call Rescue 1122.\n"
    "یہ ایمرجنسی ہو سکتی ہے۔ فوراً قریبی ہسپتال جائیں یا 1122 پر کال کریں۔"
)
NOT_SURE = (
    "I could not find this medicine. Check the spelling on the box, or ask a pharmacist.\n"
    "یہ دوا نہیں ملی۔ ڈبے پر نام دوبارہ دیکھیں یا فارماسسٹ سے پوچھیں۔"
)

app = Flask(__name__)
medknow = MedKnow()
# shortcut: the last choices of each person are only in memory, use the database if the bot must survive a restart
last_choices = {}


def write_report(medicine, language):
    report = make_report(medicine, language)
    careful = "احتیاط" if language == "ur" else "Be careful"
    effects = "مضر اثرات" if language == "ur" else "Side effects"
    lines = [f"*{report['name']}*", report["summary"]]
    for title, facts in [(effects, report["side_effects"]), (careful, report["warnings"])]:
        if facts:
            lines.append(f"*{title}*\n" + "\n".join(f"- {fact}" for fact in facts))
    text = "\n\n".join(lines)[:LONGEST - 300]   # keep room for the lines that must always be there
    if not report["checked"]:
        text += "\n\n" + ("ہماری ٹیم نے ابھی اس کی تصدیق نہیں کی۔" if language == "ur" else "Not checked by our team yet.")
    return text + "\n" + report["note"]


def write_reply(answer, person):
    """Turn the answer into a list of WhatsApp messages."""
    last_choices.pop(person, None)
    if answer["kind"] == "medicine":
        medicine = answer["medicine"]
        return [write_report(medicine, language) for language in (["en", "ur"] if medicine["ours"] else ["en"])]
    if answer["kind"] == "emergency":
        return [EMERGENCY]
    if not answer.get("choices"):
        return [NOT_SURE]

    choices = answer["choices"][:9]
    last_choices[person] = choices
    if answer["kind"] == "group":
        title = f"This sounds like: {answer['group']}. If you already have one of these, send its number to read about it:"
    else:
        title = "Did you mean one of these? Compare with your box, then send the number:"
    return ["\n".join([title, *(f"{number}. {choice['name']}" for number, choice in enumerate(choices, 1))])]


def read_file(url, kind):
    """Download the photo or voice note from Twilio and find the answer. Nothing is saved."""
    reply = requests.get(url, auth=(ACCOUNT, TOKEN), timeout=10)
    reply.raise_for_status()
    file = BytesIO(reply.content)
    if kind.startswith("image/"):
        return medknow.ask_photo(file)[1]
    sound, rate = soundfile.read(file)   # WhatsApp sends ogg, the speech tool needs wav
    wav = BytesIO()
    soundfile.write(wav, sound, rate, format="WAV", subtype="PCM_16")
    wav.seek(0)
    return medknow.ask(speech_to_text(wav))


def find_messages(form):
    person, text = form.get("From", ""), form.get("Body", "").strip()[:200]
    kind = form.get("MediaContentType0", "")
    if kind.startswith(("image/", "audio/")):
        try:
            return write_reply(read_file(form["MediaUrl0"], kind), person)
        except (requests.RequestException, sr.RequestError, soundfile.LibsndfileError, OSError):
            return ["I could not open this file. Please type the medicine name.\nفائل نہیں کھل سکی۔ براہ کرم دوا کا نام لکھیں۔"]

    choices = last_choices.get(person, [])
    if text.isdecimal() and 1 <= int(text) <= len(choices):
        return write_reply({"kind": "medicine", "medicine": choices[int(text) - 1]}, person)
    if not text or text.lower() in ["hi", "hello", "help", "salam"]:
        return [HELP]
    return write_reply(medknow.ask(text), person)


@app.post("/whatsapp")
def whatsapp():
    # Only Twilio knows our token, so a wrong signature means that someone else sent this
    signature = request.headers.get("X-Twilio-Signature", "")
    if not RequestValidator(TOKEN).validate(PUBLIC_URL + "/whatsapp", request.form, signature):
        abort(403)
    response = MessagingResponse()
    for message in find_messages(request.form):
        response.message(message)
    return str(response), 200, {"Content-Type": "text/xml"}


if __name__ == "__main__":
    photo_model.reader()   # open EasyOCR now, because Twilio waits only 15 seconds for an answer
    app.run(port=5000)
