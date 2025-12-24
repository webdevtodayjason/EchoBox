import streamlit as st
import os
import json
import tempfile
from pathlib import Path
from datetime import datetime

# Page config
st.set_page_config(
    page_title="Chatterbox Voice Studio",
    page_icon="🎙️",
    layout="wide"
)

# Directories
VOICE_CLONES_DIR = Path("voice_clones")
OUTPUTS_DIR = Path("outputs")
VOICE_CLONES_DIR.mkdir(exist_ok=True)
OUTPUTS_DIR.mkdir(exist_ok=True)

# Paralinguistic tags supported by Chatterbox
PARALINGUISTIC_TAGS = {
    "Laugh": "[laugh]",
    "Chuckle": "[chuckle]",
    "Cough": "[cough]",
}

# Initialize session state
if "model" not in st.session_state:
    st.session_state.model = None
if "model_type" not in st.session_state:
    st.session_state.model_type = None
if "text_area" not in st.session_state:
    st.session_state.text_area = ""


def get_device():
    """Detect the best available device (CUDA or CPU - MPS has quality issues with Turbo)."""
    import torch
    if torch.cuda.is_available():
        return "cuda"
    # Skip MPS - causes gibberish output with Turbo model on Apple Silicon
    return "cpu"


def load_model(model_type="turbo"):
    """Load the Chatterbox TTS model."""
    # If model type changed, clear the old model
    if st.session_state.model_type != model_type:
        st.session_state.model = None
        st.session_state.model_type = model_type

    if st.session_state.model is None:
        model_name = "Turbo" if model_type == "turbo" else "Standard"
        with st.spinner(f"Loading Chatterbox {model_name} model... (this may take a moment)"):
            try:
                import torch
                device = get_device()
                device_names = {"cuda": "NVIDIA GPU", "mps": "Apple Silicon GPU", "cpu": "CPU"}

                if model_type == "turbo":
                    from chatterbox.tts_turbo import ChatterboxTurboTTS
                    st.session_state.model = ChatterboxTurboTTS.from_pretrained(device=device)
                else:
                    from chatterbox.tts import ChatterboxTTS
                    st.session_state.model = ChatterboxTTS.from_pretrained(device=device)

                st.success(f"{model_name} model loaded on {device_names.get(device, device)}!")
            except Exception as e:
                st.error(f"Failed to load model: {e}")
                return None
    return st.session_state.model


def get_saved_voices():
    """Get list of saved voice clones."""
    voices = []
    for f in VOICE_CLONES_DIR.glob("*.wav"):
        meta_file = f.with_suffix(".json")
        meta = {}
        if meta_file.exists():
            with open(meta_file) as mf:
                meta = json.load(mf)
        voices.append({
            "name": meta.get("name", f.stem),
            "path": str(f),
            "description": meta.get("description", ""),
            "created": meta.get("created", "Unknown")
        })
    return voices


def save_voice_clone(audio_bytes, name, description=""):
    """Save a voice clone reference."""
    filename = f"{name.replace(' ', '_').lower()}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    wav_path = VOICE_CLONES_DIR / f"{filename}.wav"
    meta_path = VOICE_CLONES_DIR / f"{filename}.json"

    with open(wav_path, "wb") as f:
        f.write(audio_bytes)

    meta = {
        "name": name,
        "description": description,
        "created": datetime.now().isoformat()
    }
    with open(meta_path, "w") as f:
        json.dump(meta, f)

    return wav_path


def convert_to_mp3(wav_path, output_path):
    """Convert WAV to MP3."""
    try:
        from pydub import AudioSegment
        audio = AudioSegment.from_wav(wav_path)
        audio.export(output_path, format="mp3")
        return True
    except Exception as e:
        st.error(f"MP3 conversion failed: {e}")
        return False


def insert_tag(tag):
    """Insert a paralinguistic tag at the end of text."""
    current = st.session_state.get("text_area", "")
    st.session_state.text_area = current + f" {tag} "


# Main UI
st.title("🎙️ Chatterbox Voice Studio")
st.markdown("Voice cloning and text-to-speech with emotional expressions")

# Sidebar for voice management
with st.sidebar:
    st.header("📁 Voice Library")

    # Upload new voice
    st.subheader("Add New Voice Clone")

    audio_data = None

    clone_upload_tab, clone_record_tab = st.tabs(["📁 Upload", "🎙️ Record"])

    with clone_upload_tab:
        uploaded_file = st.file_uploader(
            "Upload reference audio (WAV, ~10s recommended)",
            type=["wav", "mp3", "ogg", "flac"],
            help="Upload a clear audio sample of the voice you want to clone",
            key="clone_file_upload"
        )
        if uploaded_file:
            audio_data = uploaded_file.read()
            # Convert to WAV if needed
            if not uploaded_file.name.endswith('.wav'):
                try:
                    from pydub import AudioSegment
                    import io
                    audio = AudioSegment.from_file(io.BytesIO(audio_data))
                    wav_buffer = io.BytesIO()
                    audio.export(wav_buffer, format="wav")
                    audio_data = wav_buffer.getvalue()
                except Exception as e:
                    st.error(f"Conversion failed: {e}")
                    audio_data = None

    with clone_record_tab:
        recorded_audio = st.audio_input(
            "Record your voice (~10s recommended)",
            key="clone_mic_input"
        )
        if recorded_audio:
            audio_data = recorded_audio.read()
            st.audio(audio_data)

    if audio_data:
        voice_name = st.text_input("Voice name", placeholder="e.g., Sarah")
        voice_desc = st.text_input("Description (optional)", placeholder="e.g., Friendly female voice")

        if st.button("💾 Save Voice Clone", type="primary"):
            if voice_name:
                path = save_voice_clone(audio_data, voice_name, voice_desc)
                st.success(f"Voice '{voice_name}' saved!")
                st.rerun()
            else:
                st.warning("Please enter a voice name")

    st.divider()

    # List saved voices
    st.subheader("Saved Voices")
    saved_voices = get_saved_voices()

    if saved_voices:
        for voice in saved_voices:
            with st.expander(f"🎤 {voice['name']}"):
                st.caption(voice['description'] or "No description")
                st.caption(f"Created: {voice['created'][:10] if voice['created'] != 'Unknown' else 'Unknown'}")
                if st.button("🗑️ Delete", key=f"del_{voice['path']}"):
                    os.remove(voice['path'])
                    meta_path = Path(voice['path']).with_suffix(".json")
                    if meta_path.exists():
                        os.remove(meta_path)
                    st.rerun()
    else:
        st.info("No saved voices yet. Upload a reference audio to get started!")

# Main content area
col1, col2 = st.columns([2, 1])

with col1:
    st.header("✍️ Text to Speech")

    # Tag insertion buttons
    st.subheader("Insert Expression Tags")
    tag_cols = st.columns(len(PARALINGUISTIC_TAGS) + 1)

    for i, (tag_name, tag_value) in enumerate(PARALINGUISTIC_TAGS.items()):
        with tag_cols[i]:
            if st.button(f"😄 {tag_name}", help=f"Insert {tag_value}"):
                insert_tag(tag_value)

    with tag_cols[-1]:
        st.markdown("**Tip:** Click to insert at end")

    # Custom tag dropdown
    custom_tag = st.selectbox(
        "Or select expression to insert:",
        ["-- Select --"] + list(PARALINGUISTIC_TAGS.keys()),
        help="Select an expression tag to add to your text"
    )

    if custom_tag != "-- Select --" and st.button("➕ Insert Selected"):
        insert_tag(PARALINGUISTIC_TAGS[custom_tag])

    # Text input area
    text = st.text_area(
        "Enter your text:",
        height=150,
        placeholder="Type your text here. Use [laugh], [chuckle], or [cough] for expressions.\n\nExample: Hi there! [chuckle] I'm so glad to hear from you.",
        key="text_area"
    )

    # Show tag reference
    with st.expander("📖 Expression Tags Reference"):
        st.markdown("""
        **Supported paralinguistic tags:**
        - `[laugh]` - A full laugh
        - `[chuckle]` - A soft chuckle
        - `[cough]` - A cough sound

        **Example usage:**
        ```
        Hi there, Sarah here [chuckle], have you got one minute to chat?
        ```

        **Tips:**
        - Place tags where you want the expression to occur
        - Tags work best when placed naturally in the flow of speech
        - Don't overuse tags - one or two per paragraph is usually enough
        """)

with col2:
    st.header("⚙️ Settings")

    # Voice selection
    st.subheader("Voice Selection")

    voice_options = ["Upload new..."] + [v['name'] for v in saved_voices]
    selected_voice = st.selectbox("Select voice:", voice_options)

    voice_path = None

    if selected_voice == "Upload new...":
        temp_audio_bytes = None

        upload_tab, record_tab = st.tabs(["📁 Upload File", "🎙️ Record Mic"])

        with upload_tab:
            temp_audio = st.file_uploader(
                "Upload reference audio for this generation:",
                type=["wav", "mp3", "ogg", "flac"],
                key="temp_voice_upload"
            )
            if temp_audio:
                temp_audio_bytes = temp_audio.read()
                # Convert if not WAV
                if not temp_audio.name.endswith('.wav'):
                    try:
                        from pydub import AudioSegment
                        import io
                        audio = AudioSegment.from_file(io.BytesIO(temp_audio_bytes))
                        wav_buffer = io.BytesIO()
                        audio.export(wav_buffer, format="wav")
                        temp_audio_bytes = wav_buffer.getvalue()
                    except:
                        pass

        with record_tab:
            recorded = st.audio_input(
                "Record reference audio:",
                key="temp_voice_mic"
            )
            if recorded:
                temp_audio_bytes = recorded.read()
                st.audio(temp_audio_bytes)

        if temp_audio_bytes:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                tmp.write(temp_audio_bytes)
                voice_path = tmp.name
    else:
        # Find the saved voice path
        for v in saved_voices:
            if v['name'] == selected_voice:
                voice_path = v['path']
                break

    st.divider()

    # Model selection
    st.subheader("Model")
    model_choice = st.radio(
        "Select model:",
        ["Turbo (fast, short text)", "Standard (slower, longer text)"],
        horizontal=False,
        help="Turbo: Fast, supports [laugh]/[chuckle]/[cough] sounds, best for 1-2 sentences.\nStandard: Slower but better for longer text."
    )
    model_type = "turbo" if "Turbo" in model_choice else "standard"

    st.divider()

    # Generation parameters
    st.subheader("Generation Parameters")

    exaggeration = st.slider(
        "Exaggeration",
        min_value=0.0,
        max_value=1.0,
        value=0.5,
        step=0.1,
        help="Higher values = more dramatic/expressive speech (0.7+ recommended for expressive)"
    )

    cfg_weight = st.slider(
        "CFG Weight",
        min_value=0.0,
        max_value=1.0,
        value=0.5,
        step=0.1,
        help="Lower values (~0.3) = slower, more deliberate pacing. Set to 0 to disable accent transfer."
    )

    st.divider()

    # Output format
    st.subheader("Output Format")
    output_format = st.radio("Save as:", ["MP3", "WAV"], horizontal=True)

# Generate button
st.divider()

col_gen1, col_gen2, col_gen3 = st.columns([1, 2, 1])

with col_gen2:
    generate_btn = st.button(
        "🎧 Generate Speech",
        type="primary",
        use_container_width=True,
        disabled=not text.strip() or not voice_path
    )

if not text.strip():
    st.info("👆 Enter some text above to generate speech")
elif not voice_path:
    st.info("👆 Select or upload a voice to use")

if generate_btn and text.strip() and voice_path:
    model = load_model(model_type)

    if model:
        with st.spinner(f"Generating speech with {model_type.title()} model..."):
            try:
                import torchaudio as ta
                import torch

                # Generate audio
                wav = model.generate(
                    text,
                    audio_prompt_path=voice_path,
                    exaggeration=exaggeration,
                    cfg_weight=cfg_weight
                )

                # Save output
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                wav_output = OUTPUTS_DIR / f"output_{timestamp}.wav"
                ta.save(str(wav_output), wav, model.sr)

                # Convert to MP3 if needed
                if output_format == "MP3":
                    mp3_output = OUTPUTS_DIR / f"output_{timestamp}.mp3"
                    if convert_to_mp3(str(wav_output), str(mp3_output)):
                        final_output = mp3_output
                        os.remove(wav_output)  # Remove intermediate WAV
                    else:
                        final_output = wav_output
                        st.warning("MP3 conversion failed, saved as WAV instead")
                else:
                    final_output = wav_output

                st.success(f"Generated! Saved to: {final_output}")

                # Audio player
                st.audio(str(final_output))

                # Download button
                with open(final_output, "rb") as f:
                    st.download_button(
                        label=f"⬇️ Download {output_format}",
                        data=f.read(),
                        file_name=final_output.name,
                        mime=f"audio/{'mpeg' if output_format == 'MP3' else 'wav'}"
                    )

            except Exception as e:
                st.error(f"Generation failed: {e}")
                import traceback
                st.code(traceback.format_exc())

# Footer
st.divider()
st.caption("Powered by [Chatterbox TTS](https://huggingface.co/ResembleAI/chatterbox) by Resemble AI")
