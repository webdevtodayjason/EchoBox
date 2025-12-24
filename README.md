# EchoBox

Voice cloning and text-to-speech studio powered by [Chatterbox TTS](https://huggingface.co/ResembleAI/chatterbox) from Resemble AI. Clone any voice from a 10-second sample, add expressive sounds like laughs and coughs, and generate natural speech.

## Features

- **Voice Cloning**: Upload a reference audio sample or record from microphone (~10 seconds recommended)
- **Voice Library**: Save and manage multiple voice clones for reuse
- **Paralinguistic Tags**: Insert expression sounds like `[laugh]`, `[chuckle]`, `[cough]` (Turbo model only)
- **Model Selection**: Choose between Turbo (fast, short text) and Standard (longer text) models
- **Adjustable Parameters**: Control expressiveness and pacing with exaggeration and CFG weight sliders
- **MP3/WAV Export**: Download generated audio in your preferred format
- **Microphone Recording**: Record reference audio directly in the browser

## Supported Expression Tags (Turbo Model)

| Tag | Description |
|-----|-------------|
| `[laugh]` | A full laugh sound |
| `[chuckle]` | A soft chuckle |
| `[cough]` | A cough sound |

**Example:**
```
Hey, thanks for being here today. [chuckle]
I promise I'm not sick, this room is just dry. [cough]
```

## Requirements

- Python 3.10 or 3.11
- FFmpeg (for MP3 conversion)
- ~7GB disk space for model weights (downloaded on first run)

### Hardware

| Platform | Device Used | Notes |
|----------|-------------|-------|
| **NVIDIA GPU** | CUDA | Best performance and quality (recommended) |
| **Apple Silicon** | CPU | MPS has quality issues with Turbo model, CPU fallback is used |
| **Other** | CPU | Works but slower |

## Installation

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd chatterbox
```

### 2. Install FFmpeg

**macOS:**
```bash
brew install ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt update && sudo apt install ffmpeg
```

**RHEL/Rocky/DGX OS:**
```bash
sudo dnf install ffmpeg
```

### 3. Create a virtual environment (recommended)

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 4. Install Python dependencies

```bash
pip install -r requirements.txt
```

## Running the App

```bash
streamlit run app.py --server.port 3057
```

The app will open in your browser at http://localhost:3057

### Running on a Remote Server (DGX, etc.)

```bash
streamlit run app.py --server.port 3057 --server.address 0.0.0.0
```

Then access via `http://<server-ip>:3057`

## Usage

### 1. Add a Voice Clone

1. In the sidebar, go to "Add New Voice Clone"
2. Choose **Upload** tab to upload an audio file, or **Record** tab to use your microphone
3. Provide ~10 seconds of clear speech
4. Enter a name and optional description
5. Click "Save Voice Clone"

### 2. Generate Speech

1. Select a saved voice from the dropdown (or upload/record a new one)
2. Choose your model:
   - **Turbo**: Fast, supports expression tags, best for 1-3 sentences
   - **Standard**: Slower, better for longer text, tags are spoken not performed
3. Type your text in the text area
4. Use the expression tag buttons to insert `[laugh]`, `[chuckle]`, or `[cough]`
5. Adjust parameters:
   - **Exaggeration** (0-1): Higher = more dramatic/expressive
   - **CFG Weight** (0-1): Lower = slower, more deliberate pacing
6. Choose output format (MP3 or WAV)
7. Click "Generate Speech"
8. Listen to preview and download

## Model Comparison

| Feature | Turbo | Standard |
|---------|-------|----------|
| Speed | ~1x real-time (CPU), faster on CUDA | ~2-3 min for 40s audio |
| Expression tags | Performed as sounds | Spoken as words |
| Best for | Short text (1-3 sentences) | Longer text, paragraphs |
| Quality on long text | May have artifacts | More consistent |

## File Structure

```
chatterbox/
├── app.py              # Main Streamlit application
├── requirements.txt    # Python dependencies
├── README.md           # This file
├── voice_clones/       # Saved voice clone references (.wav + .json metadata)
└── outputs/            # Generated audio files
```

## Configuration

### Generation Parameters

- **Exaggeration** (default 0.5): Controls emotional expressiveness
  - Lower (0.0-0.3): More neutral, subtle
  - Higher (0.7-1.0): More dramatic, expressive

- **CFG Weight** (default 0.5): Controls pacing and accent transfer
  - Lower (~0.3): Slower, more deliberate pacing
  - Set to 0: Disables accent transfer from reference

## Troubleshooting

### Model loading fails
- Ensure you have enough disk space (~7GB for both models)
- Check your internet connection for initial download
- Models are cached in `~/.cache/huggingface/hub/`

### MP3 conversion fails
- Verify FFmpeg is installed: `ffmpeg -version`
- The app will fall back to WAV if MP3 conversion fails

### Gibberish/garbled output (Apple Silicon)
- The app automatically uses CPU instead of MPS for better quality
- This is a known issue with the Turbo model on Apple Silicon
- For best results, use an NVIDIA GPU with CUDA

### Generation is slow
- NVIDIA GPU with CUDA is recommended for fastest generation
- CPU generation works at roughly real-time speed
- Turbo model is faster than Standard model

### Out of memory
- Close other GPU-intensive applications
- Try shorter text inputs
- Use CPU if GPU memory is limited

## Deployment on NVIDIA DGX / GPU Servers

1. Clone the repo to your DGX/GPU server
2. Install dependencies as above
3. Run with:
   ```bash
   streamlit run app.py --server.port 3057 --server.address 0.0.0.0
   ```
4. The app will automatically detect CUDA and use the GPU
5. Expected performance: 5-10x faster than CPU, potentially better quality

## Credits

- [Chatterbox TTS](https://github.com/resemble-ai/chatterbox) by Resemble AI
- Built with [Streamlit](https://streamlit.io/)
