"""
Audio assembly module
Concatenates audio segments into final audiobook
"""
import torch
import torchaudio as ta
from typing import List
from pathlib import Path
import config


class AudioAssembler:
    """Assembles audio segments into final audiobook"""

    def __init__(self, sample_rate: int = 24000, verbose: bool = True):
        self.sample_rate = sample_rate
        self.verbose = verbose

    def create_silence(self, duration: float) -> torch.Tensor:
        """Create a silent audio segment of specified duration in seconds"""
        num_samples = int(duration * self.sample_rate)
        return torch.zeros(1, num_samples)

    def load_segment(self, segment_path: str) -> torch.Tensor:
        """Load an audio segment"""
        try:
            waveform, sr = ta.load(segment_path)

            # Resample if necessary
            if sr != self.sample_rate:
                resampler = ta.transforms.Resample(sr, self.sample_rate)
                waveform = resampler(waveform)

            # Convert to mono if stereo
            if waveform.shape[0] > 1:
                waveform = torch.mean(waveform, dim=0, keepdim=True)

            return waveform

        except Exception as e:
            print(f"Error loading segment {segment_path}: {e}")
            # Return 1 second of silence as fallback
            return self.create_silence(1.0)

    def concatenate_segments(self, segment_paths: List[str],
                           tagged_paragraphs: List = None) -> torch.Tensor:
        """
        Concatenate all segments with appropriate silence between them
        Returns combined audio tensor
        """
        if not segment_paths:
            raise ValueError("No segments to concatenate")

        audio_segments = []

        for i, segment_path in enumerate(segment_paths):
            if self.verbose and i % 10 == 0:
                print(f"Loading segment {i+1}/{len(segment_paths)}...")

            # Load segment
            segment = self.load_segment(segment_path)
            audio_segments.append(segment)

            # Add silence after each segment
            # Check if next paragraph is a chapter (if we have that info)
            if tagged_paragraphs and i < len(tagged_paragraphs):
                is_next_chapter = (i + 1 < len(tagged_paragraphs) and
                                  tagged_paragraphs[i + 1].get('is_chapter', False))

                if is_next_chapter:
                    silence = self.create_silence(config.SILENCE_BETWEEN_CHAPTERS)
                else:
                    silence = self.create_silence(config.SILENCE_BETWEEN_PARAGRAPHS)
            else:
                silence = self.create_silence(config.SILENCE_BETWEEN_PARAGRAPHS)

            # Don't add silence after the last segment
            if i < len(segment_paths) - 1:
                audio_segments.append(silence)

        if self.verbose:
            print("Concatenating all segments...")

        # Concatenate all segments
        final_audio = torch.cat(audio_segments, dim=1)

        if self.verbose:
            duration = final_audio.shape[1] / self.sample_rate
            print(f"Final audiobook duration: {duration/60:.2f} minutes ({duration:.1f} seconds)")

        return final_audio

    def save_audiobook(self, audio: torch.Tensor, output_path: str):
        """Save final audiobook to file"""
        output_path = Path(output_path)

        if self.verbose:
            print(f"Saving audiobook to {output_path}...")

        try:
            ta.save(str(output_path), audio, self.sample_rate)
            if self.verbose:
                file_size_mb = output_path.stat().st_size / (1024 * 1024)
                print(f"Audiobook saved successfully! Size: {file_size_mb:.2f} MB")

        except Exception as e:
            print(f"Error saving audiobook: {e}")
            raise

    def assemble(self, segment_paths: List[str],
                output_filename: str = None,
                tagged_paragraphs: List = None) -> str:
        """
        Main assembly pipeline
        Concatenate segments and save final audiobook
        Returns path to final audiobook file
        """
        # Concatenate segments
        final_audio = self.concatenate_segments(segment_paths, tagged_paragraphs)

        # Determine output path
        if output_filename is None:
            output_filename = f"{config.DEFAULT_OUTPUT_FILENAME}.{config.DEFAULT_OUTPUT_FORMAT}"

        output_path = config.FINAL_DIR / output_filename

        # Save audiobook
        self.save_audiobook(final_audio, output_path)

        return str(output_path)


if __name__ == "__main__":
    # Test the assembler
    print("=== Testing Audio Assembler ===")

    assembler = AudioAssembler()

    # Create some test audio segments
    print("Creating test segments...")
    test_segments = []

    for i in range(3):
        # Create a simple tone (440 Hz for 0.5 seconds)
        duration = 0.5
        frequency = 440 + (i * 100)  # Different frequency for each segment
        t = torch.linspace(0, duration, int(assembler.sample_rate * duration))
        waveform = torch.sin(2 * 3.14159 * frequency * t).unsqueeze(0)

        # Save test segment
        segment_path = config.SEGMENTS_DIR / f"test_segment_{i}.wav"
        ta.save(str(segment_path), waveform, assembler.sample_rate)
        test_segments.append(str(segment_path))

    print(f"Created {len(test_segments)} test segments")

    # Test concatenation
    print("\nTesting concatenation...")
    final_path = assembler.assemble(test_segments, "test_audiobook.wav")

    print(f"\nTest complete! Generated: {final_path}")
    print("You can play this file to verify the assembly worked correctly")
