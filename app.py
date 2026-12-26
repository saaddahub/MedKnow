"""The MedKnow web page.  Run:  streamlit run app.py"""
from html import escape
from pathlib import Path

import speech_recognition as sr
import streamlit as st

from medknow.answer import make_report
from medknow.brain import MedKnow
from medknow.database import DB_FILE
from medknow.group_model import MODEL_FILE as GROUP_FILE
from medknow.photo_model import MODEL_FILE as PHOTO_FILE
from medknow.voice import LANGUAGES, speech_to_text

TITLES = {
    "en": {"uses": "Used for", "side_effects": "Side effects", "others": "Other brands with the same ingredients", "warnings": "Be careful"},
    "ur": {"uses": "کس لیے استعمال ہوتی ہے", "side_effects": "مضر اثرات", "warnings": "احتیاط"},
}


@st.cache_resource(show_spinner="Opening the medicine list. This takes a few seconds the first time.")
def load_medknow():
    return MedKnow()


# ---------- showing one medicine ----------

def fact_list(report, part, language):
    if not report[part]:
        return ""
    items = "".join(f"<li>{escape(text)}</li>" for text in report[part])
    box = "careful" if part == "warnings" else "fact"
    return f'<section class="{box}"><h3>{TITLES[language][part]}</h3><ul>{items}</ul></section>'


def english_face(medicine):
    report = make_report(medicine, "en")
    contains = f'<p class="contains">Contains {escape(medicine["ingredients"])}</p>' if medicine["ingredients"] else ""
    return f"""<div class="face english"><div class="band"><h2>{escape(report["name"])}</h2></div><div class="print">
        {contains}
        <div class="facts">{fact_list(report, "uses", "en")}{fact_list(report, "side_effects", "en")}</div>
        {fact_list(report, "warnings", "en")}{fact_list(report, "others", "en")}</div></div>"""


def urdu_face(medicine):
    if not medicine["ours"]:
        text = '<p class="contains">یہ دوا ہماری فہرست میں نہیں ہے، اس لیے اس کی معلومات صرف انگریزی میں ہیں۔</p>'
        return f'<div class="face urdu" lang="ur"><div class="band"></div><div class="print">{text}</div></div>'
    report = make_report(medicine, "ur")
    facts = "".join(fact_list(report, part, "ur") for part in ["uses", "side_effects", "warnings"])
    contains = f'اس میں <bdi>{escape(medicine["ingredients"])}</bdi> ہوتا ہے۔'
    return f"""<div class="face urdu" lang="ur"><div class="band"><h2>{escape(report["name"])}</h2></div>
        <div class="print"><p class="contains">{contains}</p>{facts}</div></div>"""


def show_medicine(medicine, urdu=True):
    report = make_report(medicine)
    faces = english_face(medicine) + (urdu_face(medicine) if urdu else "")
    st.html(f'<div class="pack {"" if medicine["ours"] else "not-ours"}">{faces}</div>')

    if report["checked"]:
        status = "Checked by our team."
    elif medicine["ours"]:
        status = "Not checked by our team yet. Compare it with the official label."
    else:
        status = "Not checked. This comes from a Kaggle dataset, not from an official source."
    link = f' <a href="{escape(report["source"])}" target="_blank" rel="noopener">See the source</a>.' if report["source"].startswith("https://") else ""
    number = f'DRAP registration no. {escape(medicine["drap_number"])}. ' if medicine["drap_number"] else ""
    st.html(f'<p class="strip"><strong>{status}</strong>{link}<br>{number}{report["note"]}</p>')


# ---------- showing the answer ----------

def choose(clean):
    st.session_state.chosen = clean


def forget_choice():
    st.session_state.pop("chosen", None)


def show_choices(choices):
    for start in range(0, len(choices), 3):
        for column, medicine in zip(st.columns(3), choices[start:start + 3]):
            kind = "ours" if medicine["ours"] else "other"
            with column.container(key=f"choice-{kind}-{medicine['clean'].replace(' ', '-')}"):
                st.button(medicine["name"], key=medicine["clean"], on_click=choose, args=[medicine["clean"]], width="stretch")
                st.caption(medicine["ingredients"] if medicine["ours"] else "Not on our own list")
    for medicine in choices:
        if medicine["clean"] == st.session_state.get("chosen"):
            show_medicine(medicine)


def show_answer(answer):
    if answer["kind"] == "medicine":
        show_medicine(answer["medicine"])
    elif answer["kind"] == "did_you_mean":
        st.header("Did you mean one of these?" if len(answer["choices"]) > 1 else "Did you mean this one?")
        st.write("Compare the name with your box, then choose it.")
        show_choices(answer["choices"])
    elif answer["kind"] == "group":
        st.header(f"This sounds like: {answer['group']}")
        if answer["choices"]:
            st.write("If you already have one of these medicines, choose it to read about it. We are not telling you to take any of them.")
            show_choices(answer["choices"])
        else:
            st.write("We have no medicine from this group on our list yet. If you know the name, type it above.")
    elif answer["kind"] == "emergency":
        st.error("This may be an emergency. Go to the nearest hospital now, or call Rescue 1122.")
    else:
        st.header("We could not find this medicine")
        st.write("Check the spelling on the box, or say what it is for, like “fever medicine”. If you are not sure, ask a pharmacist.")


# ---------- the two pages ----------

def find_page():
    way = st.segmented_control("How do you want to ask?", ["Type", "Photo of the box", "Voice"], default="Type", required=True, label_visibility="collapsed")
    if way == "Type":
        text = st.text_input("Which medicine?", placeholder="agmentin", max_chars=200, on_change=forget_choice)
        st.caption("Write a name, even if the spelling is wrong, or what it is for: bukhar ki dawai, بخار کی دوا")
        if text.strip():
            show_answer(medknow.ask(text))
    elif way == "Photo of the box":
        photo = st.file_uploader("Photo of the box, with the name facing you", type=["jpg", "jpeg", "png"])
        st.caption("We read the photo and do not keep it.")
        if photo:
            show_photo_answer(photo)


    else:
        language = st.radio("Which language will you speak?", LANGUAGES, horizontal=True)
        recording = st.audio_input("Say the medicine name, or what it is for")
        st.caption("Your recording is sent to Google to turn it into text. We do not keep it.")
        if recording:
            show_voice_answer(recording, language)


def show_voice_answer(recording, language):
    try:
        with st.spinner("Listening to your recording."):
            if st.session_state.get("voice_id") != (recording.file_id, language):   # send each recording only once
                st.session_state.voice_text = speech_to_text(recording, language)
                st.session_state.voice_id = (recording.file_id, language)
                forget_choice()
    except (sr.RequestError, OSError):
        st.error("We could not reach the speech service. Check your internet, or type the name instead.")
        return
    text = st.session_state.voice_text
    if text:
        st.write(f"We heard **{text}**. If this is wrong, record it again or type the name.")
        show_answer(medknow.ask(text))
    else:
        st.write("We could not understand the recording. Speak close to the microphone and try again.")


def show_photo_answer(photo):
    try:
        with st.spinner("Reading the box. This can take up to a minute."):
            if st.session_state.get("photo_id") != photo.file_id:   # read each photo only once
                st.session_state.photo_answer = medknow.ask_photo(photo)
                st.session_state.photo_id = photo.file_id
                forget_choice()
    except OSError:   # Pillow could not open the file
        st.error("We could not open this file. Try another photo, saved as JPG or PNG.")
        return
    name, answer = st.session_state.photo_answer
    if name:
        st.write(f"We read the name as **{name}**. If this is wrong, type the name instead.")
    show_answer(answer)


def compare_page():
    for column, label, example in zip(st.columns(2), ["First medicine", "Second medicine"], ["Panadol", "Brufen"]):
        with column:
            text = st.text_input(label, placeholder=example, max_chars=200)
            if not text.strip():
                continue
            answer = medknow.ask(text)
            medicine = answer.get("medicine")
            if answer.get("choices"):
                names = {choice["name"]: choice for choice in answer["choices"]}
                picked = st.selectbox("Did you mean?", names, index=None, placeholder="Choose the medicine", key=f"pick {label}")
                medicine = names.get(picked)
            if medicine:
                show_medicine(medicine, urdu=False)
            elif not answer.get("choices"):
                show_answer(answer)


st.set_page_config(page_title="MedKnow", page_icon=":material/pill:", layout="wide")
st.html(Path("style.css"))
page = st.navigation(
    [st.Page(find_page, title="Find a medicine", default=True), st.Page(compare_page, title="Compare two")], position="top"
)
st.title("MedKnow")
if not all(file.exists() for file in [DB_FILE, GROUP_FILE, PHOTO_FILE]):
    st.warning("The models are not ready yet. Run this once, then reload the page:")
    st.code("python prepare.py")
    st.stop()
medknow = load_medknow()
page.run()
