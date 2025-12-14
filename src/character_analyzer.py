"""
Character analysis module
Uses LLM (Qwen via Ollama) to extract characters and their attributes
"""
import json
import re
from typing import List, Dict
import requests
import config


class CharacterAnalyzer:
    """Analyzes text to extract characters and their attributes"""

    def __init__(self, verbose: bool = True):
        self.verbose = verbose
        self.ollama_url = f"{config.OLLAMA_BASE_URL}/api/generate"

    def _call_ollama(self, prompt: str) -> str:
        """Call Ollama API"""
        payload = {
            "model": config.OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": config.LLM_TEMPERATURE,
                "num_predict": config.LLM_MAX_TOKENS,
            }
        }

        try:
            response = requests.post(self.ollama_url, json=payload, timeout=120)
            response.raise_for_status()
            result = response.json()
            return result.get('response', '').strip()
        except Exception as e:
            print(f"Error calling Ollama: {e}")
            raise

    def _extract_json_from_response(self, response: str) -> dict:
        """Extract JSON from LLM response, handling markdown code blocks"""
        # Try to find JSON in markdown code blocks first
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)
        else:
            # Try to find raw JSON
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
            else:
                raise ValueError("No JSON found in response")

        try:
            return json.loads(json_str)
        except json.JSONDecodeError as e:
            print(f"Failed to parse JSON: {json_str}")
            raise

    def extract_characters(self, text: str) -> List[Dict[str, str]]:
        """
        Extract all characters from text
        Returns list of characters with attributes
        """
        # For very long texts, we might need to chunk and merge results
        # For now, let's process the whole text (or first N words)
        words = text.split()
        if len(words) > config.CHUNK_SIZE * 5:
            # Sample from beginning, middle, and end
            sample_text = (
                ' '.join(words[:config.CHUNK_SIZE]) + '\n...\n' +
                ' '.join(words[len(words)//2:len(words)//2 + config.CHUNK_SIZE]) + '\n...\n' +
                ' '.join(words[-config.CHUNK_SIZE:])
            )
        else:
            sample_text = text

        prompt = f"""You are analyzing a story to extract character information for text-to-speech voice assignment.

Analyze this text and extract ALL speaking characters (characters who have dialogue).

For each character, determine:
- name: The character's name
- gender: male, female, or unknown
- age_group: young (child/teen/young adult), middle (adult), or old (elderly)

Return ONLY valid JSON in this exact format, with no additional text:
{{
  "characters": [
    {{"name": "Character Name", "gender": "male", "age_group": "old"}},
    {{"name": "Another Character", "gender": "female", "age_group": "young"}}
  ]
}}

Text to analyze:
{sample_text}

JSON response:"""

        if self.verbose:
            print("Extracting characters from text...")

        response = self._call_ollama(prompt)

        try:
            data = self._extract_json_from_response(response)
            characters = data.get('characters', [])

            if self.verbose:
                print(f"Extracted {len(characters)} characters:")
                for char in characters:
                    print(f"  - {char['name']}: {char['gender']}, {char['age_group']}")

            return characters

        except (ValueError, json.JSONDecodeError) as e:
            print(f"Failed to parse character extraction response: {e}")
            print(f"Response was: {response}")
            # Return empty list if parsing fails
            return []

    def enrich_character_data(self, characters: List[Dict]) -> List[Dict]:
        """
        Add additional metadata to character data
        """
        enriched = []
        for char in characters:
            enriched_char = {
                'name': char['name'],
                'gender': char.get('gender', 'unknown'),
                'age_group': char.get('age_group', 'middle'),
                'normalized_name': char['name'].lower().strip(),
            }
            enriched.append(enriched_char)

        return enriched

    def analyze(self, text: str) -> Dict[str, any]:
        """
        Main analysis pipeline
        Extract characters and enrich data
        """
        characters = self.extract_characters(text)
        enriched_characters = self.enrich_character_data(characters)

        # Add narrator as a special character
        result = {
            'characters': enriched_characters,
            'character_count': len(enriched_characters),
            'has_narrator': True  # Always have a narrator
        }

        if config.SAVE_INTERMEDIATE_JSON:
            output_path = config.TEMP_DIR / "characters.json"
            with open(output_path, 'w') as f:
                json.dump(result, f, indent=2)
            if self.verbose:
                print(f"Saved character data to {output_path}")

        return result


if __name__ == "__main__":
    # Test the analyzer
    analyzer = CharacterAnalyzer()

    test_text = """
    Chapter 1

    The old wizard Gandalf looked at the young hobbit with tired eyes. "You must go," he said.

    "But I don't want to!" Frodo protested, his voice shaking. "Why me?"

    Gandalf sighed deeply. He had seen this same fear in many eyes before.

    "Because," the wizard began, "you are the only one who can."

    Suddenly, the door burst open. Aragorn strode in, his weathered face stern. "We have no time for this," he said.

    The elf maiden Arwen appeared behind him, her voice soft but firm. "The enemy approaches."
    """

    result = analyzer.analyze(test_text)
    print("\n=== Analysis Result ===")
    print(json.dumps(result, indent=2))
