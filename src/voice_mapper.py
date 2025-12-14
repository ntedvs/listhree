"""
Voice mapping module
Maps characters to voice reference files
"""
import json
from typing import Dict, List
from pathlib import Path
import config


class VoiceMapper:
    """Maps characters to appropriate voice files"""

    def __init__(self, verbose: bool = True):
        self.verbose = verbose
        self.voice_library = config.VOICE_LIBRARY
        self.mapping_rules = config.VOICE_MAPPING_RULES

    def validate_voice_files(self) -> bool:
        """Check if all required voice files exist"""
        missing_files = []

        for voice_name, voice_path in self.voice_library.items():
            if not voice_path.exists():
                missing_files.append(str(voice_path))

        if missing_files:
            print("ERROR: Missing voice reference files:")
            for f in missing_files:
                print(f"  - {f}")
            return False

        if self.verbose:
            print(f"All {len(self.voice_library)} voice files found")

        return True

    def map_character_to_voice(self, character: Dict) -> str:
        """
        Map a single character to a voice file
        Returns voice key from VOICE_LIBRARY
        """
        gender = character.get('gender', 'unknown')
        age_group = character.get('age_group', 'middle')

        # Look up in mapping rules
        voice_key = self.mapping_rules.get((gender, age_group))

        if voice_key is None:
            # Default fallback
            if self.verbose:
                print(f"Warning: No mapping for ({gender}, {age_group}), using male_middle")
            voice_key = 'male_middle'

        return voice_key

    def create_voice_mapping(self, characters: List[Dict]) -> Dict[str, str]:
        """
        Create complete mapping from character names to voice file paths
        Returns dict: {character_name: voice_file_path}
        """
        voice_mapping = {}

        # Add narrator first
        voice_mapping['narrator'] = str(self.voice_library['narrator'])

        # Map each character
        for character in characters:
            char_name = character['name']
            voice_key = self.map_character_to_voice(character)
            voice_path = self.voice_library[voice_key]

            voice_mapping[char_name] = str(voice_path)

            if self.verbose:
                print(f"  {char_name} ({character['gender']}, {character['age_group']}) -> {voice_key}")

        if config.SAVE_INTERMEDIATE_JSON:
            output_path = config.TEMP_DIR / "voice_mapping.json"
            with open(output_path, 'w') as f:
                json.dump(voice_mapping, f, indent=2)
            if self.verbose:
                print(f"Saved voice mapping to {output_path}")

        return voice_mapping

    def get_voice_for_speaker(self, speaker: str, voice_mapping: Dict[str, str]) -> str:
        """
        Get voice file path for a speaker
        Returns path to voice file
        """
        # Normalize speaker name
        voice_path = voice_mapping.get(speaker)

        if voice_path is None:
            # Default to narrator if speaker not found
            if self.verbose:
                print(f"Warning: No voice mapping for '{speaker}', using narrator")
            voice_path = voice_mapping.get('narrator', str(self.voice_library['narrator']))

        return voice_path


if __name__ == "__main__":
    # Test the mapper
    mapper = VoiceMapper()

    # Check if voice files exist
    print("=== Checking voice files ===")
    all_exist = mapper.validate_voice_files()

    if all_exist:
        print("\n=== Testing character mapping ===")
        test_characters = [
            {"name": "Gandalf", "gender": "male", "age_group": "old"},
            {"name": "Frodo", "gender": "male", "age_group": "young"},
            {"name": "Arwen", "gender": "female", "age_group": "young"},
            {"name": "Galadriel", "gender": "female", "age_group": "old"},
        ]

        voice_mapping = mapper.create_voice_mapping(test_characters)

        print("\n=== Voice Mapping ===")
        for speaker, voice_path in voice_mapping.items():
            print(f"{speaker}: {voice_path}")

        print("\n=== Testing speaker lookup ===")
        print(f"Gandalf's voice: {mapper.get_voice_for_speaker('Gandalf', voice_mapping)}")
        print(f"Unknown speaker: {mapper.get_voice_for_speaker('RandomPerson', voice_mapping)}")
    else:
        print("\nPlease add voice reference files to the voices/ directory")
