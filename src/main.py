#!/usr/bin/env python3
"""
Listhree - Main Orchestrator
Converts text files into expressive audiobooks with character voices
"""
import argparse
import sys
from pathlib import Path
import json

import config
from preprocessing import TextPreprocessor
from character_analyzer import CharacterAnalyzer
from dialogue_tagger import DialogueTagger
from voice_mapper import VoiceMapper
from tts_generator import TTSGenerator
from audio_assembler import AudioAssembler


class AudiobookGenerator:
    """Main orchestrator for audiobook generation"""

    def __init__(self, verbose: bool = True):
        self.verbose = verbose
        self.preprocessor = TextPreprocessor(verbose=verbose)
        self.character_analyzer = CharacterAnalyzer(verbose=verbose)
        self.voice_mapper = VoiceMapper(verbose=verbose)
        self.tts_generator = TTSGenerator(verbose=verbose)

    def generate(self, input_file: str, output_filename: str = None,
                use_llm_tagging: bool = True) -> str:
        """
        Main pipeline to generate audiobook
        Returns path to final audiobook file
        """
        print("=" * 60)
        print("AUDIOBOOK GENERATOR")
        print("=" * 60)

        # Step 1: Preprocess text
        print("\n[1/6] Preprocessing text...")
        paragraphs = self.preprocessor.preprocess(input_file)

        if not paragraphs:
            print("Error: No paragraphs found in input file")
            sys.exit(1)

        # Combine all text for character analysis
        full_text = "\n\n".join(p['text'] for p in paragraphs)

        # Step 2: Analyze characters
        print("\n[2/6] Analyzing characters...")
        character_data = self.character_analyzer.analyze(full_text)
        characters = character_data['characters']

        if not characters:
            print("Warning: No characters detected. Using only narrator voice.")
            characters = []

        # Step 3: Map characters to voices
        print("\n[3/6] Mapping characters to voices...")
        if not self.voice_mapper.validate_voice_files():
            print("\nError: Voice files are missing!")
            print("Please add the required voice reference files.")
            sys.exit(1)

        voice_mapping = self.voice_mapper.create_voice_mapping(characters)

        # Step 4: Tag paragraphs with speakers
        print("\n[4/6] Tagging paragraphs with speakers...")
        tagger = DialogueTagger(characters, verbose=self.verbose)
        tagged_paragraphs = tagger.tag_paragraphs(
            paragraphs,
            use_llm=use_llm_tagging
        )

        # Step 5: Generate TTS for each paragraph
        print("\n[5/6] Generating speech (this will take a while)...")
        segment_paths = self.tts_generator.generate_audiobook(
            tagged_paragraphs,
            voice_mapping
        )

        # Step 6: Assemble final audiobook
        print("\n[6/6] Assembling final audiobook...")
        assembler = AudioAssembler(
            sample_rate=self.tts_generator.sample_rate,
            verbose=self.verbose
        )

        if output_filename is None:
            # Use input filename as base
            input_path = Path(input_file)
            output_filename = f"{input_path.stem}_audiobook.wav"

        final_path = assembler.assemble(
            segment_paths,
            output_filename,
            tagged_paragraphs
        )

        print("\n" + "=" * 60)
        print("GENERATION COMPLETE!")
        print("=" * 60)
        print(f"\nAudiobook saved to: {final_path}")

        # Print statistics
        total_paragraphs = len(tagged_paragraphs)
        total_characters = len(characters)
        print(f"\nStatistics:")
        print(f"  Total paragraphs: {total_paragraphs}")
        print(f"  Total characters: {total_characters}")
        print(f"  Voice files used: {len(voice_mapping)}")

        return final_path


def main():
    """Command-line interface"""
    parser = argparse.ArgumentParser(
        description="Generate expressive audiobooks from text files with character voices"
    )

    parser.add_argument(
        "input_file",
        help="Path to input text file (txt, md, etc.)"
    )

    parser.add_argument(
        "-o", "--output",
        help="Output filename (default: <input>_audiobook.wav)",
        default=None
    )

    parser.add_argument(
        "--no-llm-tagging",
        action="store_true",
        help="Use simple rule-based tagging instead of LLM (faster but less accurate)"
    )

    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Reduce output verbosity"
    )

    parser.add_argument(
        "--device",
        choices=["cuda", "mps", "cpu"],
        default=None,
        help="Device for TTS model (default: auto-detect)"
    )

    args = parser.parse_args()

    # Validate input file
    if not Path(args.input_file).exists():
        print(f"Error: Input file not found: {args.input_file}")
        sys.exit(1)

    # Override device if specified
    if args.device:
        config.TTS_DEVICE = args.device

    # Create generator
    generator = AudiobookGenerator(verbose=not args.quiet)

    # Generate audiobook
    try:
        final_path = generator.generate(
            args.input_file,
            args.output,
            use_llm_tagging=not args.no_llm_tagging
        )

        print("\n✓ Success! Your audiobook is ready.")
        print(f"  {final_path}")

    except KeyboardInterrupt:
        print("\n\nGeneration interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nError during generation: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
