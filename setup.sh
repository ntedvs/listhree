#!/bin/bash
# Setup script for Listhree

echo "===================================="
echo "Listhree - Setup"
echo "===================================="
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.10 or higher."
    exit 1
fi

echo "✓ Python 3 found: $(python3 --version)"

# Check if uv is installed
if command -v uv &> /dev/null; then
    echo "✓ uv found: $(uv --version)"
    echo ""
    echo "Setting up virtual environment with uv..."
    uv venv -p 3.10
    source .venv/bin/activate
    echo "Installing dependencies with uv..."
    uv pip install -r requirements.txt
else
    echo "⚠ uv not found, using pip instead"
    echo ""
    echo "Setting up virtual environment with venv..."
    python3 -m venv venv
    source venv/bin/activate
    echo "Installing dependencies with pip..."
    pip install -r requirements.txt
fi

echo ""
echo "===================================="
echo "Checking Ollama..."
echo "===================================="

# Check if Ollama is installed
if ! command -v ollama &> /dev/null; then
    echo "❌ Ollama is not installed."
    echo "Please install Ollama from: https://ollama.ai"
    echo "Then run: ollama pull qwen3:latest"
    exit 1
fi

echo "✓ Ollama found"

# Check if qwen3:latest is installed
if ollama list | grep -q "qwen3:latest"; then
    echo "✓ qwen3:latest model found"
else
    echo "⚠ qwen3:latest model not found"
    echo "Pulling qwen3:latest model (this may take a while)..."
    ollama pull qwen3:latest
fi

echo ""
echo "===================================="
echo "Checking voice files..."
echo "===================================="

VOICE_FILES=(
    "narrator.wav"
    "female_young.wav"
    "female_middle.wav"
    "female_old.wav"
    "male_young.wav"
    "male_middle.wav"
    "male_old.wav"
)

MISSING_FILES=()

for voice_file in "${VOICE_FILES[@]}"; do
    if [ -f "voices/$voice_file" ]; then
        echo "✓ $voice_file"
    else
        echo "❌ $voice_file (missing)"
        MISSING_FILES+=("$voice_file")
    fi
done

if [ ${#MISSING_FILES[@]} -gt 0 ]; then
    echo ""
    echo "⚠ Missing voice reference files!"
    echo "Please add the following files to the voices/ directory:"
    for file in "${MISSING_FILES[@]}"; do
        echo "  - voices/$file"
    done
    echo ""
    echo "See README.md for requirements and where to get voice samples."
else
    echo ""
    echo "✓ All voice files present!"
fi

echo ""
echo "===================================="
echo "Setup Complete!"
echo "===================================="
echo ""
echo "Next steps:"
echo "1. If voice files are missing, add them to the voices/ directory"
echo "2. Make sure Ollama is running: ollama serve"
echo "3. Run the example: python src/main.py examples/example_story.txt"
echo ""
echo "For more information, see README.md"
