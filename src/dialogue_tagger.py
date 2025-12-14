"""
Dialogue tagging module
Uses LLM to attribute each paragraph to a speaker
"""
import json
import re
from typing import List, Dict
import requests
import config


class DialogueTagger:
    """Tags paragraphs with speaker information"""

    def __init__(self, characters: List[Dict], verbose: bool = True):
        self.characters = characters
        self.verbose = verbose
        self.ollama_url = f"{config.OLLAMA_BASE_URL}/api/generate"

        # Create a mapping of normalized names for matching
        self.character_names = [char['name'] for char in characters]
        self.normalized_names = {char['normalized_name']: char['name']
                                for char in characters}

    def _call_ollama(self, prompt: str) -> str:
        """Call Ollama API"""
        payload = {
            "model": config.OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": config.LLM_TEMPERATURE,
                "num_predict": 200,  # We only need a short response
            }
        }

        try:
            response = requests.post(self.ollama_url, json=payload, timeout=60)
            response.raise_for_status()
            result = response.json()
            return result.get('response', '').strip()
        except Exception as e:
            print(f"Error calling Ollama: {e}")
            raise

    def _detect_speaker_simple(self, paragraph: str) -> str:
        """
        Simple rule-based speaker detection
        Returns character name or 'narrator'
        """
        # Check if paragraph contains dialogue
        has_quotes = '"' in paragraph or '"' in paragraph or '"' in paragraph

        if not has_quotes:
            return 'narrator'

        # Look for common dialogue attribution patterns
        # "text," he/she said
        # "text," Name said
        # Name said, "text"

        for char_name in self.character_names:
            # Check if character name appears near dialogue
            if char_name.lower() in paragraph.lower():
                return char_name

        # Default to narrator if no character identified
        return 'narrator'

    def _detect_speaker_llm(self, paragraph: str, context: str = "") -> str:
        """
        LLM-based speaker detection
        More accurate but slower
        """
        character_list = ", ".join(self.character_names)

        prompt = f"""You are identifying who is speaking in a paragraph from a story.

Known characters: {character_list}

Rules:
- If the paragraph is narration (no dialogue), respond with: NARRATOR
- If the paragraph contains dialogue from a character, respond with the character's name EXACTLY as listed above
- If unsure, respond with: NARRATOR

Context (previous text):
{context}

Paragraph to analyze:
{paragraph}

Who is the primary speaker? Respond with ONLY the name or NARRATOR, nothing else:"""

        response = self._call_ollama(prompt)

        # Clean up response
        speaker = response.strip().upper()

        # Check if it matches a known character (case-insensitive)
        for char_name in self.character_names:
            if char_name.upper() == speaker:
                return char_name

        # Check if it's NARRATOR
        if speaker == 'NARRATOR':
            return 'narrator'

        # Default to narrator if unclear
        return 'narrator'

    def tag_paragraphs(self, paragraphs: List[Dict],
                      use_llm: bool = True,
                      context_window: int = 2) -> List[Dict]:
        """
        Tag each paragraph with speaker
        Returns paragraphs with added 'speaker' field
        """
        tagged_paragraphs = []

        for i, para in enumerate(paragraphs):
            # Skip chapter headings
            if para.get('is_chapter', False):
                para['speaker'] = 'narrator'
                tagged_paragraphs.append(para)
                continue

            # Get context for better speaker detection
            context = ""
            if i > 0 and context_window > 0:
                context_start = max(0, i - context_window)
                context_paras = paragraphs[context_start:i]
                context = "\n".join(p['text'] for p in context_paras)

            # Detect speaker
            if use_llm:
                try:
                    speaker = self._detect_speaker_llm(para['text'], context)
                except Exception as e:
                    if self.verbose:
                        print(f"LLM detection failed for paragraph {i}, using simple method: {e}")
                    speaker = self._detect_speaker_simple(para['text'])
            else:
                speaker = self._detect_speaker_simple(para['text'])

            para['speaker'] = speaker
            tagged_paragraphs.append(para)

            if self.verbose and i % 10 == 0:
                print(f"Tagged paragraph {i}/{len(paragraphs)}")

        if self.verbose:
            print(f"\nTagging complete. Speaker distribution:")
            speaker_counts = {}
            for p in tagged_paragraphs:
                speaker = p['speaker']
                speaker_counts[speaker] = speaker_counts.get(speaker, 0) + 1

            for speaker, count in sorted(speaker_counts.items(),
                                        key=lambda x: x[1], reverse=True):
                print(f"  {speaker}: {count} paragraphs")

        if config.SAVE_INTERMEDIATE_JSON:
            output_path = config.TEMP_DIR / "tagged_paragraphs.json"
            with open(output_path, 'w') as f:
                json.dump(tagged_paragraphs, f, indent=2)
            if self.verbose:
                print(f"Saved tagged paragraphs to {output_path}")

        return tagged_paragraphs


if __name__ == "__main__":
    # Test the tagger
    test_characters = [
        {"name": "Gandalf", "gender": "male", "age_group": "old", "normalized_name": "gandalf"},
        {"name": "Frodo", "gender": "male", "age_group": "young", "normalized_name": "frodo"},
    ]

    tagger = DialogueTagger(test_characters)

    test_paragraphs = [
        {
            'index': 0,
            'text': 'The old wizard looked at the young hobbit with tired eyes.',
            'is_chapter': False,
        },
        {
            'index': 1,
            'text': '"You must go," Gandalf said gravely.',
            'is_chapter': False,
        },
        {
            'index': 2,
            'text': '"But I don\'t want to!" Frodo protested.',
            'is_chapter': False,
        },
    ]

    tagged = tagger.tag_paragraphs(test_paragraphs, use_llm=False)

    print("\n=== Tagged Paragraphs ===")
    for p in tagged:
        print(f"\n[{p['speaker']}]")
        print(f"{p['text'][:100]}...")
