import io
import json
import os
import re
from typing import Any

from google import genai
from google.genai import types
from PIL import Image


TEXT_MODEL = "gemini-2.5-flash"
IMAGE_MODEL = "gemini-2.5-flash-image"


def get_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is not set. Copy .env.example to .env and add your key."
        )
    return genai.Client(api_key=api_key)


def _extract_json(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return json.loads(text)


def build_recipe_prompt(
    ingredients: list[str],
    mode: str,
    cuisine: str,
    extra_notes: str,
) -> str:
    ingredient_list = ", ".join(ingredients)
    mode_rules = (
        "CREATIVE MODE: The home cook has some ingredients but may be missing others. "
        "You may suggest a recipe that needs a short shopping list from a typical Hong Kong "
        "supermarket (ParknShop, Wellcome, etc.) — but sometimes a satisfying dish can still "
        "be made with what they have. If shopping is needed, keep it to 1–4 easy-to-find items."
        if mode == "creative"
        else "STRICT MODE: Use ONLY the listed ingredients plus basic pantry staples "
        "(salt, pepper, cooking oil, water). Do NOT suggest buying anything new."
    )

    cuisine_hint = {
        "hong_kong": "Prefer classic Hong Kong home-cooking or cha chaan teng vibes — simple, comforting, not restaurant-fancy.",
        "western": "Prefer simple Western home cooking suited to HK kitchens — pasta, sandwiches, baked dishes, etc.",
        "either": "Pick whichever style fits the ingredients best — HK or Western — keep it approachable.",
    }[cuisine]

    notes = f"\nExtra preferences: {extra_notes}" if extra_notes.strip() else ""

    return f"""You are a friendly home-cook recipe assistant based in Hong Kong.

{mode_rules}

Cuisine direction: {cuisine_hint}

Available ingredients: {ingredient_list}
{notes}

Create ONE simple recipe (30 minutes or less, beginner-friendly).

Return ONLY valid JSON with this exact shape:
{{
  "title": "Recipe name with 2-4 relevant food emojis",
  "style": "Hong Kong" or "Western",
  "emoji_banner": "A string of 6-10 food emojis matching the dish",
  "summary": "One appetizing sentence with emojis",
  "servings": 2,
  "time_minutes": 20,
  "ingredients_have": [
    {{"item": "name with emoji", "amount": "qty"}}
  ],
  "ingredients_need": [
    {{"item": "name with emoji", "amount": "qty", "where_to_buy": "e.g. Wellcome / ParknShop"}}
  ],
  "steps": [
    {{"step": 1, "instruction": "Clear step with emojis", "tip": "optional HK kitchen tip"}}
  ],
  "shopping_note": "Short note about what to pick up, or empty string if nothing needed",
  "image_prompt": "Detailed photorealistic food photography prompt for the finished dish on a Hong Kong home dining table, natural light, appetizing, no text overlay"
}}

Rules:
- Sprinkle food emojis generously in title, summary, ingredients, and steps.
- Keep instructions short and practical for a small HK kitchen.
- ingredients_need can be an empty array in strict mode or when nothing extra is required.
- Output JSON only, no markdown fences."""


def generate_recipe(
    ingredients: list[str],
    mode: str,
    cuisine: str,
    extra_notes: str = "",
) -> dict[str, Any]:
    client = get_client()
    prompt = build_recipe_prompt(ingredients, mode, cuisine, extra_notes)

    response = client.models.generate_content(
        model=TEXT_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.9 if mode == "creative" else 0.4,
            response_mime_type="application/json",
        ),
    )

    text = response.text or ""
    return _extract_json(text)


def generate_dish_image(image_prompt: str) -> Image.Image | None:
    client = get_client()

    response = client.models.generate_content(
        model=IMAGE_MODEL,
        contents=image_prompt,
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=types.ImageConfig(aspect_ratio="4:3"),
        ),
    )

    for part in response.candidates[0].content.parts:
        if part.inline_data is not None:
            return Image.open(io.BytesIO(part.inline_data.data))

    return None
