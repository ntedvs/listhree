# Listhree

An AI-powered audiobook generator that converts text files into expressive, multi-character audiobooks using voice cloning and large language models.

## Overview

Listhree automatically transforms written stories into professional-sounding audiobooks with character-specific voices. It uses local AI models to intelligently identify characters, analyze their demographics, attribute dialogue, and generate natural-sounding speech with distinct voices for each character.

### Key Features

- **Intelligent Character Analysis**: Automatically detects characters and their attributes (gender, age) using local LLM
- **Multi-Character Voice Cloning**: Generates distinct voices for different characters based on demographic profiles
- **Smart Dialogue Attribution**: Accurately assigns paragraphs to appropriate speakers
- **Privacy-Preserving**: Runs entirely locally using Ollama - no cloud services required
- **Device Flexibility**: Supports Mac M-series GPU (MPS), CUDA GPUs, and CPU
- **Checkpoint & Recovery**: Saves progress and handles errors gracefully
- **Configurable Pipeline**: LLM-based or rule-based tagging, customizable voice mappings

## Requirements

- **Python**: 3.10 or higher
- **Ollama**: Local LLM server with Qwen3:latest model
- **Hardware**:
  - Mac M1/M2/M3/M4 (recommended for MPS acceleration)
  - NVIDIA GPU with CUDA support, or
  - CPU (slower but functional)
- **Storage**: ~500MB for models and dependencies
- **Voice Files**: 7 reference voice samples (see Voice Setup below)

## Installation

### Quick Start

```bash
# Clone the repository
git clone <repository-url>
cd listhree

# Run the setup script
./setup.sh
```

The setup script will:

1. Check Python 3.10+ installation
2. Create a virtual environment
3. Install all dependencies
4. Validate Ollama installation and Qwen3 model
5. Verify voice files are present

### Manual Installation

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install and start Ollama
# Visit https://ollama.ai for installation instructions
ollama pull qwen3:latest
```

## Voice Setup

Listhree requires 7 voice reference files in the `voices/` directory:

- `narrator.wav` - Professional neutral narrator voice
- `female_young.wav` - Young female character (teenage/young adult)
- `female_middle.wav` - Middle-aged female character
- `female_old.wav` - Elderly female character
- `male_young.wav` - Young male character (teenage/young adult)
- `male_middle.wav` - Middle-aged male character
- `male_old.wav` - Elderly male character

Each voice file should be:

- **Format**: WAV (16-bit or 24-bit PCM)
- **Duration**: 5-30 seconds
- **Quality**: Clear speech without background noise
- **Content**: Natural speaking (a sentence or two)

## Usage

### Basic Usage

```bash
python src/main.py examples/example_story.txt
```

This generates an audiobook at `output/final/example_story_audiobook.wav`.

### Advanced Options

```bash
python src/main.py input.txt [OPTIONS]
```

**Options:**

- `-o OUTPUT`, `--output OUTPUT`: Custom output filename (default: `{input}_audiobook.wav`)
- `--no-llm-tagging`: Disable LLM-based dialogue tagging (faster but less accurate)
- `--device DEVICE`: Force specific device (`cuda`, `mps`, or `cpu`)
- `-v`, `--verbose`: Enable verbose output for debugging

**Examples:**

```bash
# Custom output filename
python src/main.py story.txt -o my_audiobook.wav

# Fast mode (rule-based tagging)
python src/main.py story.txt --no-llm-tagging

# Force CPU usage
python src/main.py story.txt --device cpu

# Verbose mode for debugging
python src/main.py story.txt -v
```

## How It Works

Listhree uses a 6-step pipeline to generate audiobooks:

### 1. Text Preprocessing

- Loads and cleans the input text file
- Splits text into paragraphs
- Detects chapter headings
- Prepares context windows for analysis

### 2. Character Analysis

- Uses Ollama + Qwen3 LLM to extract speaking characters
- Identifies character attributes:
  - **Gender**: male, female, or unknown
  - **Age group**: young, middle, or old
- Results cached in `temp/characters.json`

### 3. Voice Mapping

- Maps each character to an appropriate voice file
- Uses demographic attributes (gender + age) to select voices
- Falls back to default voices for unknown characters
- Mapping saved to `temp/voice_mapping.json`

### 4. Dialogue Tagging

- Attributes each paragraph to a speaker
- **LLM mode** (default): Uses Ollama for intelligent attribution
- **Rule-based mode**: Fast pattern matching for quotes
- Tagged paragraphs saved to `temp/tagged_paragraphs.json`

### 5. TTS Generation

- Loads Chatterbox TTS model with voice cloning
- Generates audio for each paragraph using assigned voice
- Saves individual segments to `output/segments/`
- Checkpoint saves every N segments for recovery

### 6. Audio Assembly

- Loads all audio segments
- Concatenates with configurable silence:
  - 0.3s between paragraphs
  - 1.0s between chapters
- Normalizes audio (24kHz sample rate, mono)
- Saves final audiobook to `output/final/`

## Project Structure

```
listhree/
├── src/                      # Core application modules
│   ├── main.py               # Main orchestrator and CLI
│   ├── preprocessing.py      # Text preprocessing
│   ├── character_analyzer.py # LLM-based character extraction
│   ├── voice_mapper.py       # Character-to-voice mapping
│   ├── dialogue_tagger.py    # Speaker attribution
│   ├── tts_generator.py      # Voice cloning and TTS
│   ├── audio_assembler.py    # Audio concatenation
│   └── config.py             # Configuration management
├── voices/                   # Voice reference WAV files
├── output/                   # Generated audiobooks
│   ├── segments/             # Individual paragraph audio
│   └── final/                # Final assembled audiobooks
├── temp/                     # Cached JSON files
├── examples/                 # Example input stories
├── requirements.txt          # Python dependencies
├── setup.sh                  # Automated setup script
└── README.md                 # This file
```

## Configuration

The `src/config.py` file contains all configurable parameters:

### Paths

- Input/output directories
- Voice file locations
- Cache directories

### LLM Settings

- Ollama API endpoint (default: `http://localhost:11434`)
- Model name (default: `qwen3:latest`)
- Temperature and token limits

### TTS Parameters

- Sample rate (default: 24000 Hz)
- Device selection
- Checkpoint frequency

### Audio Assembly

- Silence durations between paragraphs/chapters
- Audio normalization settings

### Voice Library

- Character-to-voice mapping rules
- Demographic-based voice selection

## Troubleshooting

### Ollama Connection Issues

```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Start Ollama
ollama serve

# Verify Qwen3 model is installed
ollama list
ollama pull qwen3:latest
```

### Voice File Errors

```
Error: Missing voice file: voices/narrator.wav
```

Ensure all 7 voice files are present in the `voices/` directory.

### TTS Generation Fails

If TTS generation fails, check:

1. Sufficient disk space in `output/segments/`
2. Valid voice reference files (WAV format, clear audio)
3. Enough RAM/VRAM for the model (4GB+ recommended)

### Device Selection Issues

```bash
# For Mac M-series GPU issues, try CPU fallback
python src/main.py input.txt --device cpu

# For CUDA issues, verify PyTorch CUDA support
python -c "import torch; print(torch.cuda.is_available())"
```

### Slow Performance

- Use `--no-llm-tagging` for faster processing (trades accuracy)
- Reduce input file size or split into smaller chunks
- Ensure Ollama is running locally (not via network)
- Use GPU acceleration (MPS or CUDA) instead of CPU

## Performance Notes

- **Processing Time**: ~5-10 minutes per 1000 words (LLM mode, Mac M1)
- **Fast Mode** (`--no-llm-tagging`): ~2-3 minutes per 1000 words
- **First Run**: Slower due to model loading and caching
- **Subsequent Runs**: Faster with cached character/tagging data

## Input File Format

Listhree accepts plain text files (`.txt`, `.md`, etc.) with:

- Standard paragraph breaks (blank lines)
- Optional chapter headings
- Dialogue in quotes or natural prose
- No special formatting required

**Example:**

```
Chapter 1: The Beginning

Sarah looked out the window. "It's going to rain," she said.

Tom laughed. "You always say that!"

The narrator explains what happens next in the story.

Chapter 2: Continuation

More story content here...
```

## Limitations

- Requires 7 voice reference files (manual creation)
- English language primarily (Qwen3 supports others but not optimized)
- Processing time scales with input length
- Voice quality depends on reference file quality
- Character limit per Ollama request (~8000 tokens)

## Advanced Usage

### Custom Voice Mappings

Edit `src/config.py` to customize character-to-voice rules:

```python
VOICE_LIBRARY = {
    ("male", "old"): "voices/custom_wizard.wav",
    ("female", "young"): "voices/custom_hero.wav",
    # ... more mappings
}
```

### Batch Processing

```bash
for file in stories/*.txt; do
    python src/main.py "$file"
done
```

### Debugging Cache

Inspect cached files in `temp/` to debug character detection or tagging:

- `characters.json` - Detected characters and attributes
- `voice_mapping.json` - Character-to-voice assignments
- `tagged_paragraphs.json` - Paragraph-to-speaker mapping

## Contributing

Contributions are welcome! Areas for improvement:

- Additional language support
- Alternative TTS engines
- Web interface
- Batch processing optimizations
- Voice file generation tools
- Enhanced character detection

## Acknowledgments

- **Chatterbox TTS** for voice cloning capabilities
- **Ollama** for local LLM inference
- **Qwen3** language model for character analysis
- **PyTorch** for audio processing infrastructure
