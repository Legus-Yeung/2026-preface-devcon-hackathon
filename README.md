# HK Pantry Chef

A Streamlit recipe builder for Hong Kong home kitchens. Enter your ingredients, pick **Creative** or **Strict** mode, and Gemini generates an emoji-rich recipe plus a photo of the finished dish.

## Requirements

- Python 3.10+
- A [Gemini API key](https://aistudio.google.com/apikey)

## Setup

```bash
git clone <repo-url>
cd 2026-preface-devcon-hackathon

python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# Add your key to .env:
# GEMINI_API_KEY=your_key_here
```

## Run

```bash
streamlit run app.py
```

Open the URL shown in the terminal (usually http://localhost:8501).

## Modes

- **Creative** — may suggest a few items to pick up at a local supermarket
- **Strict** — uses only the ingredients you list (plus basic pantry staples)
