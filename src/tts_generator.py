"""
TTS generation module
Uses Chatterbox to generate speech for each paragraph
"""
import torch
import torchaudio as ta
from typing import List, Dict
from pathlib import Path
import config


class TTSGenerator:
    """Generates speech using Chatterbox TTS"""

    def __init__(self, verbose: bool = True):
        self.verbose = verbose
        self.device = config.TTS_DEVICE
        self.model = None
        self.sample_rate = None

    def load_model(self):
        """Load Chatterbox TTS model"""
        if self.verbose:
            print(f"Loading Chatterbox TTS model on {self.device}...")

        try:
            from chatterbox.tts import ChatterboxTTS

            # Handle device mapping for model loading
            if self.device == "mps":
                # For Mac M1/M2/M3/M4
                map_location = torch.device("mps")
                torch_load_original = torch.load

                def patched_torch_load(*args, **kwargs):
                    if 'map_location' not in kwargs:
                        kwargs['map_location'] = map_location
                    return torch_load_original(*args, **kwargs)

                torch.load = patched_torch_load

            self.model = ChatterboxTTS.from_pretrained(device=self.device)
            self.sample_rate = self.model.sr

            if self.verbose:
                print(f"Model loaded successfully. Sample rate: {self.sample_rate}")

        except Exception as e:
            print(f"Error loading Chatterbox model: {e}")
            raise

    def generate_segment(self, text: str, voice_path: str,
                        exaggeration: float = None,
                        cfg_weight: float = None) -> torch.Tensor:
        """
        Generate audio for a single text segment
        Returns audio tensor
        """
        if self.model is None:
            self.load_model()

        # Use defaults from config if not specified
        if exaggeration is None:
            exaggeration = config.TTS_EXAGGERATION
        if cfg_weight is None:
            cfg_weight = config.TTS_CFG_WEIGHT

        try:
            wav = self.model.generate(
                text,
                audio_prompt_path=voice_path,
                exaggeration=exaggeration,
                cfg_weight=cfg_weight
            )

            return wav

        except Exception as e:
            print(f"Error generating audio for text: {text[:50]}...")
            print(f"Error: {e}")
            raise

    def generate_audiobook(self, tagged_paragraphs: List[Dict],
                          voice_mapping: Dict[str, str]) -> List[str]:
        """
        Generate audio for all paragraphs
        Returns list of paths to generated audio segments
        """
        if self.model is None:
            self.load_model()

        segment_paths = []

        for i, para in enumerate(tagged_paragraphs):
            text = para['text']
            speaker = para['speaker']
            voice_path = voice_mapping.get(speaker)

            if voice_path is None:
                if self.verbose:
                    print(f"Warning: No voice mapping for speaker '{speaker}', using narrator")
                voice_path = voice_mapping.get('narrator')

            if self.verbose:
                print(f"\n[{i+1}/{len(tagged_paragraphs)}] Generating: {speaker}")
                print(f"Text preview: {text[:80]}...")

            # Generate audio
            try:
                wav = self.generate_segment(text, voice_path)

                # Save segment
                segment_path = config.SEGMENTS_DIR / f"segment_{i:04d}.wav"
                ta.save(str(segment_path), wav, self.sample_rate)
                segment_paths.append(str(segment_path))

                if self.verbose and (i + 1) % config.SAVE_CHECKPOINT_EVERY == 0:
                    print(f"Checkpoint: {i + 1}/{len(tagged_paragraphs)} segments completed")

            except Exception as e:
                print(f"Failed to generate segment {i}: {e}")
                # Create a silent segment as placeholder
                silence = torch.zeros(1, self.sample_rate)  # 1 second of silence
                segment_path = config.SEGMENTS_DIR / f"segment_{i:04d}.wav"
                ta.save(str(segment_path), silence, self.sample_rate)
                segment_paths.append(str(segment_path))

        if self.verbose:
            print(f"\nGeneration complete! Created {len(segment_paths)} audio segments")

        return segment_paths


if __name__ == "__main__":
    # Test the generator
    print("=== Testing TTS Generator ===")

    # This test requires Chatterbox to be installed and voice files to exist
    # For now, just test the class initialization

    generator = TTSGenerator()

    test_paragraphs = [
        {
            'index': 0,
            'text': 'The old wizard looked at the young hobbit with tired eyes.',
            'speaker': 'narrator',
        },
        {
            'index': 1,
            'text': 'You must go, Gandalf said gravely.',
            'speaker': 'Gandalf',
        },
    ]

    test_voice_mapping = {
        'narrator': str(config.VOICE_LIBRARY['narrator']),
        'Gandalf': str(config.VOICE_LIBRARY['male_old']),
    }

    print("Test setup complete. To run full test, ensure:")
    print("1. Chatterbox is installed (pip install chatterbox-tts)")
    print("2. Voice reference files are in voices/ directory")
    print("3. Run: python tts_generator.py")

    # Uncomment to test actual generation (requires setup)
    # segment_paths = generator.generate_audiobook(test_paragraphs, test_voice_mapping)
    # print(f"Generated {len(segment_paths)} segments")
