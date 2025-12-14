"""
Text preprocessing module
Loads and cleans text files, splits into paragraphs
"""
import re
from pathlib import Path
from typing import List, Dict
import config


class TextPreprocessor:
    """Handles text loading and preprocessing"""

    def __init__(self, verbose: bool = True):
        self.verbose = verbose

    def load_text(self, file_path: str) -> str:
        """Load text from file"""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Text file not found: {file_path}")

        with open(path, 'r', encoding='utf-8') as f:
            text = f.read()

        if self.verbose:
            print(f"Loaded {len(text)} characters from {path.name}")

        return text

    def clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        # Normalize whitespace
        text = re.sub(r'\r\n', '\n', text)  # Windows line endings
        text = re.sub(r'\r', '\n', text)    # Old Mac line endings

        # Remove excessive blank lines (more than 2 consecutive)
        text = re.sub(r'\n{3,}', '\n\n', text)

        # Normalize quotes
        text = text.replace('"', '"').replace('"', '"')
        text = text.replace("'", "'").replace("'", "'")

        # Remove page numbers (common pattern: just a number on its own line)
        text = re.sub(r'\n\s*\d+\s*\n', '\n', text)

        # Remove chapter markers if they're standalone (we can detect these better later)
        # But keep them if they're part of the text flow

        return text.strip()

    def split_into_paragraphs(self, text: str) -> List[Dict[str, any]]:
        """
        Split text into paragraphs
        Returns list of dicts with paragraph info
        """
        # Split by double newline or more
        raw_paragraphs = re.split(r'\n\s*\n', text)

        paragraphs = []
        for idx, para in enumerate(raw_paragraphs):
            # Clean up the paragraph
            para = para.strip()

            # Skip if too short
            if len(para) < config.MIN_PARAGRAPH_LENGTH:
                continue

            # Detect if it's a chapter heading
            is_chapter = self._is_chapter_heading(para)

            paragraphs.append({
                'index': idx,
                'text': para,
                'is_chapter': is_chapter,
                'word_count': len(para.split()),
                'char_count': len(para)
            })

        if self.verbose:
            print(f"Split into {len(paragraphs)} paragraphs")
            chapter_count = sum(1 for p in paragraphs if p['is_chapter'])
            print(f"Detected {chapter_count} chapter headings")

        return paragraphs

    def _is_chapter_heading(self, text: str) -> bool:
        """Detect if a paragraph is a chapter heading"""
        # Common chapter patterns
        patterns = [
            r'^Chapter\s+\d+',
            r'^CHAPTER\s+\d+',
            r'^Chapter\s+[IVX]+',  # Roman numerals
            r'^\d+\.$',  # Just a number with period
            r'^Part\s+\d+',
            r'^PART\s+\d+',
        ]

        # Check if it's short and matches a pattern
        if len(text) < 100:
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    return True

        return False

    def get_context_window(self, paragraphs: List[Dict], index: int,
                          window_size: int = 3) -> str:
        """
        Get surrounding context for a paragraph
        Useful for LLM to understand speaker in dialogue
        """
        start = max(0, index - window_size)
        end = min(len(paragraphs), index + window_size + 1)

        context_paras = paragraphs[start:end]
        return "\n\n".join(p['text'] for p in context_paras)

    def preprocess(self, file_path: str) -> List[Dict[str, any]]:
        """
        Main preprocessing pipeline
        Load -> Clean -> Split into paragraphs
        """
        text = self.load_text(file_path)
        text = self.clean_text(text)
        paragraphs = self.split_into_paragraphs(text)

        return paragraphs


if __name__ == "__main__":
    # Test the preprocessor
    preprocessor = TextPreprocessor()

    # Create a test file
    test_text = """Chapter 1

The old wizard looked at the young hobbit with tired eyes. "You must go," he said.

"But I don't want to!" Frodo protested. "Why me?"

Gandalf sighed deeply. He had seen this same fear in many eyes before. The weight of destiny was never easy to bear.

"Because," the wizard began, "you are the only one who can."

Chapter 2

The journey began at dawn. Frodo packed his bags with trembling hands."""

    test_file = config.TEMP_DIR / "test_input.txt"
    test_file.write_text(test_text)

    paragraphs = preprocessor.preprocess(str(test_file))

    print("\n=== Preprocessed Paragraphs ===")
    for p in paragraphs:
        print(f"\n[{p['index']}] Chapter: {p['is_chapter']}, Words: {p['word_count']}")
        print(f"Text: {p['text'][:100]}...")
