
import streamlit as st
import pytesseract
from PIL import Image, ImageOps
from deep_translator import GoogleTranslator
from gtts import gTTS
from io import BytesIO

st.set_page_config(
    page_title="Camera Translator",
    page_icon="📷",
    layout="centered"
)

LANGUAGES = {
    "English": ("en", "en"),
    "中文（简体）": ("zh-CN", "zh-CN"),
    "한국어": ("ko", "ko"),
    "Français": ("fr", "fr"),
    "Español": ("es", "es"),
    "ภาษาไทย": ("th", "th"),
    "Tiếng Việt": ("vi", "vi")
}

st.markdown("""
<style>
.stApp {
    background-color: #f5f7fb;
    color: #172033;
}
.block-container {
    max-width: 700px;
    padding-top: 2rem;
}
.stButton > button {
    width: 100%;
    min-height: 48px;
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)

st.title("📷 Camera Translator")
st.caption("Japan Travel Assistant")
st.write("Scan Japanese menus and signs.")

language = st.selectbox(
    "🌐 Select your language",
    list(LANGUAGES.keys())
)

target, voice_lang = LANGUAGES[language]

mode = st.radio(
    "Image source",
    ["📷 Camera", "🖼️ Upload"],
    horizontal=True
)

if mode == "📷 Camera":
    photo = st.camera_input("Take a photo")
else:
    photo = st.file_uploader(
        "Upload an image",
        type=["jpg", "jpeg", "png", "webp"]
    )

@st.cache_data(ttl=3600)
def translate_text(text, target):
    return GoogleTranslator(
        source="ja",
        target=target
    ).translate(text)

@st.cache_data(ttl=3600)
def create_audio(text, lang):
    audio = BytesIO()
    gTTS(text=text, lang=lang).write_to_fp(audio)
    return audio.getvalue()

if photo is not None:
    try:
        image = ImageOps.exif_transpose(
            Image.open(photo)
        ).convert("RGB")

        st.image(
            image,
            caption="Selected image",
            use_container_width=True
        )

        image_key = photo.getvalue()

        if st.button(
            "🔍 Scan & Translate",
            type="primary"
        ):
            st.session_state.pop("results", None)

            with st.spinner("Reading Japanese text..."):
                gray = ImageOps.grayscale(image)
                gray = ImageOps.autocontrast(gray)

                text = pytesseract.image_to_string(
                    gray,
                    lang="jpn+eng",
                    config="--psm 6"
                )

                lines = [
                    line.strip()
                    for line in text.splitlines()
                    if line.strip()
                ]

            if not lines:
                st.warning(
                    "No text found. Please try another photo."
                )
            else:
                results = []

                progress = st.progress(0)

                for i, line in enumerate(lines[:40]):
                    try:
                        translated = translate_text(
                            line, target
                        )
                    except Exception:
                        translated = None

                    results.append({
                        "original": line,
                        "translated": translated
                    })

                    progress.progress(
                        (i + 1) / min(len(lines), 40)
                    )

                progress.empty()

                st.session_state.results = results
                st.session_state.image_key = image_key
                st.session_state.target = target

        valid_results = (
            "results" in st.session_state
            and st.session_state.get("image_key") == image_key
            and st.session_state.get("target") == target
        )

        if valid_results:
            st.success("Scan completed!")
            st.subheader("🍽️ Translation results")

            for i, item in enumerate(
                st.session_state.results
            ):
                with st.container(border=True):
                    original = item["original"]
                    translated = item["translated"]

                    st.write(original)

                    if translated:
                        st.markdown("**" + translated + "**")
                    else:
                        st.warning("Translation unavailable")

                    col1, col2 = st.columns(2)

                    with col1:
                        if st.button(
                            "🔊 Japanese",
                            key=f"ja_{i}"
                        ):
                            try:
                                audio = create_audio(
                                    original, "ja"
                                )
                                st.audio(
                                    audio,
                                    format="audio/mp3",
                                    autoplay=True
                                )
                            except Exception:
                                st.error("Audio unavailable")

                    with col2:
                        if st.button(
                            "🔊 Translation",
                            key=f"tr_{i}",
                            disabled=not translated
                        ):
                            try:
                                audio = create_audio(
                                    translated,
                                    voice_lang
                                )
                                st.audio(
                                    audio,
                                    format="audio/mp3",
                                    autoplay=True
                                )
                            except Exception:
                                st.error("Audio unavailable")

    except Exception as e:
        st.error(f"Error: {e}")

else:
    st.info("Take a photo or upload a Japanese menu.")

st.divider()
st.caption("Camera Translator v1.0")
st.caption(
    "Translations may contain errors. "
    "Confirm allergies and ingredients with staff."
)
