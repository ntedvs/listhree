"""
Configuration file for audiobook generator
"""

import os
from pathlib import Path

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent  # Go up from src/ to project root
VOICES_DIR = PROJECT_ROOT / "voices"
OUTPUT_DIR = PROJECT_ROOT / "output"
SEGMENTS_DIR = OUTPUT_DIR / "segments"
FINAL_DIR = OUTPUT_DIR / "final"
TEMP_DIR = PROJECT_ROOT / "temp"

# Ensure directories exist
for dir_path in [VOICES_DIR, OUTPUT_DIR, SEGMENTS_DIR, FINAL_DIR, TEMP_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# LLM Configuration (Ollama)
OLLAMA_MODEL = "qwen3:latest"
OLLAMA_BASE_URL = "http://localhost:11434"
LLM_TEMPERATURE = 0.3  # Lower for more consistent output
LLM_MAX_TOKENS = 2048

# TTS Configuration (Chatterbox)
TTS_DEVICE = "mps"  # or "mps" for Mac, "cpu" for CPU
TTS_EXAGGERATION = 0.5  # Default emotional intensity
TTS_CFG_WEIGHT = 0.5  # Default style adherence
TTS_SAMPLE_RATE = 24000  # Chatterbox default

# Voice mapping
VOICE_LIBRARY = {
    "narrator": VOICES_DIR / "narrator.wav",
    "female_young": VOICES_DIR / "female_young.wav",
    "female_middle": VOICES_DIR / "female_middle.wav",
    "female_old": VOICES_DIR / "female_old.wav",
    "male_young": VOICES_DIR / "male_young.wav",
    "male_middle": VOICES_DIR / "male_middle.wav",
    "male_old": VOICES_DIR / "male_old.wav",
}

# Character attribute to voice mapping
VOICE_MAPPING_RULES = {
    ("male", "young"): "male_young",
    ("male", "middle"): "male_middle",
    ("male", "old"): "male_old",
    ("female", "young"): "female_young",
    ("female", "middle"): "female_middle",
    ("female", "old"): "female_old",
    ("unknown", "young"): "male_young",  # Default to male for unknown
    ("unknown", "middle"): "male_middle",
    ("unknown", "old"): "male_old",
}

# Text processing
MIN_PARAGRAPH_LENGTH = 10  # Minimum characters for a paragraph
SILENCE_BETWEEN_PARAGRAPHS = 0.3  # Seconds of silence between paragraphs
SILENCE_BETWEEN_CHAPTERS = 1.0  # Seconds of silence between chapters

# Processing
CHUNK_SIZE = 1000  # Number of words to send to LLM for character analysis
CONTEXT_WINDOW = 3  # Number of paragraphs before/after for dialogue attribution
SAVE_CHECKPOINT_EVERY = 10  # Save progress every N segments

# Output
DEFAULT_OUTPUT_FORMAT = "wav"
DEFAULT_OUTPUT_FILENAME = "audiobook"

# Debug
VERBOSE = True
SAVE_INTERMEDIATE_JSON = True  # Save character analysis and tagging results
