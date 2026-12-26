"""Checks for the WhatsApp bot. The messages are fake, so no Twilio account is needed.  Run:  python -m pytest"""
import os
from io import BytesIO
from types import SimpleNamespace

os.environ.update(TWILIO_ACCOUNT_SID="test", TWILIO_AUTH_TOKEN="test", PUBLIC_URL="https://test.example")

import numpy as np
import soundfile
import speech_recognition as sr
from twilio.request_validator import RequestValidator

import whatsapp_bot as bot
from medknow.database import our_medicines


def send(person="whatsapp:+1", **form):
    form = {"From": person, **form}
    signature = RequestValidator("test").compute_signature("https://test.example/whatsapp", form)
    reply = bot.app.test_client().post("/whatsapp", data=form, headers={"X-Twilio-Signature": signature})
    assert reply.status_code == 200
    return reply.text


def test_stranger_is_refused():
    assert bot.app.test_client().post("/whatsapp", data={"Body": "Panadol"}).status_code == 403


def test_answer_is_in_both_languages():
    reply = send(Body="Panadol")
    assert "paracetamol" in reply and "بخار" in reply and "Not checked by our team yet" in reply


def test_number_chooses_from_the_list():
    assert "1. Augmentin" in send(Body="agmentin")
    assert "could not find" in send("whatsapp:+2", Body="1")   # another person has no list
    assert "amoxicillin" in send(Body="1")


def test_emergency_and_help():
    assert "1122" in send(Body="seene mein dard hai")
    assert "Send me a medicine name" in send(Body="")


def test_no_warning_is_cut_off():
    for medicine in our_medicines().to_dict("records"):
        for language in ["en", "ur"]:
            text = bot.write_report(medicine, language)
            assert len(text) <= bot.LONGEST
            assert bot.make_report(medicine, language)["warnings"][-1] in text


def test_voice_note(monkeypatch):
    ogg = BytesIO()
    soundfile.write(ogg, np.zeros(16000), 16000, format="OGG", subtype="OPUS")
    download = SimpleNamespace(content=ogg.getvalue(), raise_for_status=lambda: None)
    monkeypatch.setattr(bot.requests, "get", lambda *args, **options: download)

    def listen(self, recording, language):
        assert language == "ur-PK" and recording.sample_rate == 16000
        return "پیناڈول"
    monkeypatch.setattr(sr.Recognizer, "recognize_google", listen, raising=False)
    assert "paracetamol" in send(MediaContentType0="audio/ogg", MediaUrl0="https://test.example/voice")


def test_broken_file(monkeypatch):
    broken = SimpleNamespace(content=b"not a photo", raise_for_status=lambda: None)
    monkeypatch.setattr(bot.requests, "get", lambda *args, **options: broken)
    for kind in ["image/jpeg", "audio/ogg"]:
        assert "could not open" in send(MediaContentType0=kind, MediaUrl0="https://test.example/file")
