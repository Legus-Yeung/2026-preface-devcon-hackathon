import os

import streamlit as st
from dotenv import load_dotenv

from services.gemini import generate_dish_image, generate_recipe

load_dotenv()

st.set_page_config(
    page_title="HK Pantry Chef",
    page_icon="🥢",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;600;800&family=Noto+Sans+TC:wght@400;700&display=swap');

    .stApp {
        background: linear-gradient(160deg, #0f0f14 0%, #1a1228 45%, #2a1020 100%);
    }

    .hero {
        text-align: center;
        padding: 1.5rem 0 2rem;
    }

    .hero h1 {
        font-family: 'Outfit', 'Noto Sans TC', sans-serif;
        font-size: clamp(2.2rem, 5vw, 3.6rem);
        font-weight: 800;
        background: linear-gradient(90deg, #ffd166, #ff6b6b, #c77dff);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.3rem;
    }

    .hero p {
        color: #c8c4d4;
        font-size: 1.05rem;
        max-width: 640px;
        margin: 0 auto;
    }

    .mode-card {
        background: rgba(255,255,255,0.06);
        border: 1px solid rgba(255,255,255,0.12);
        border-radius: 16px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.5rem;
    }

    .recipe-card {
        background: linear-gradient(145deg, rgba(255,255,255,0.08), rgba(255,255,255,0.03));
        border: 1px solid rgba(255,209,102,0.25);
        border-radius: 20px;
        padding: 1.5rem;
        margin: 1rem 0;
    }

    .emoji-banner {
        font-size: 2rem;
        letter-spacing: 0.15rem;
        text-align: center;
        padding: 0.5rem 0 1rem;
    }

    .badge {
        display: inline-block;
        background: rgba(255,107,107,0.2);
        color: #ffb4b4;
        border: 1px solid rgba(255,107,107,0.4);
        border-radius: 999px;
        padding: 0.2rem 0.75rem;
        font-size: 0.85rem;
        margin-right: 0.4rem;
    }

    .shopping-alert {
        background: rgba(255,209,102,0.12);
        border-left: 4px solid #ffd166;
        padding: 0.75rem 1rem;
        border-radius: 0 12px 12px 0;
        color: #ffe8a3;
        margin: 1rem 0;
    }

    div[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #14121c, #1e1424);
    }
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

st.markdown(
    """
    <div class="hero">
        <h1>🥢 HK Pantry Chef 🍜</h1>
        <p>Turn what's in your Hong Kong kitchen into a simple, emoji-rich recipe — with a Gemini-generated photo of the finished dish.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("### ⚙️ Settings")

    mode = st.radio(
        "Recipe mode",
        options=["creative", "strict"],
        format_func=lambda x: {
            "creative": "🎨 Creative — may suggest a quick shop",
            "strict": "✅ Strict — only what you have",
        }[x],
        help="Creative mode can suggest 1–4 items to pick up at Wellcome or ParknShop. Strict mode uses your list only.",
    )

    cuisine = st.selectbox(
        "Cuisine vibe",
        options=["hong_kong", "western", "either"],
        format_func=lambda x: {
            "hong_kong": "🏙️ Hong Kong home-style",
            "western": "🍝 Western home-style",
            "either": "🎲 Surprise me",
        }[x],
    )

    st.divider()
    st.caption("🔑 API key loaded from `.env` as `GEMINI_API_KEY`")
    if not os.getenv("GEMINI_API_KEY"):
        st.error("Missing GEMINI_API_KEY — copy `.env.example` to `.env` and add your key.")

col_input, col_preview = st.columns([1.1, 0.9], gap="large")

with col_input:
    st.markdown("### 🧺 What's in your kitchen?")
    ingredients_raw = st.text_area(
        "Ingredients (comma or newline separated)",
        placeholder="eggs, rice, soy sauce, spring onion, frozen dumplings...",
        height=140,
    )
    extra_notes = st.text_input(
        "Any preferences?",
        placeholder="e.g. no spicy, quick lunch, kid-friendly",
    )

    generate_clicked = st.button(
        "✨ Cook up a recipe",
        type="primary",
        use_container_width=True,
        disabled=not os.getenv("GEMINI_API_KEY"),
    )

with col_preview:
    st.markdown("### 📸 Preview")
    st.info("Your AI food photo will appear here after you generate a recipe.")

if "recipe" not in st.session_state:
    st.session_state.recipe = None
if "dish_image" not in st.session_state:
    st.session_state.dish_image = None


def parse_ingredients(raw: str) -> list[str]:
    parts = raw.replace("\n", ",").split(",")
    return [p.strip() for p in parts if p.strip()]


if generate_clicked:
    ingredients = parse_ingredients(ingredients_raw)
    if len(ingredients) < 2:
        st.warning("Please enter at least 2 ingredients.")
    else:
        with st.spinner("👨‍🍳 Gemini is crafting your recipe..."):
            try:
                st.session_state.recipe = generate_recipe(
                    ingredients=ingredients,
                    mode=mode,
                    cuisine=cuisine,
                    extra_notes=extra_notes,
                )
                st.session_state.dish_image = None
            except Exception as exc:
                st.error(f"Recipe generation failed: {exc}")
                st.session_state.recipe = None

        if st.session_state.recipe:
            with st.spinner("📷 Generating your dish photo..."):
                try:
                    prompt = st.session_state.recipe.get("image_prompt", "")
                    title = st.session_state.recipe.get("title", "Hong Kong home-cooked dish")
                    full_prompt = f"{prompt}. Dish: {title}. Professional food photography."
                    st.session_state.dish_image = generate_dish_image(full_prompt)
                except Exception as exc:
                    st.warning(f"Image generation failed (recipe is still ready): {exc}")

recipe = st.session_state.recipe

if recipe:
    with col_preview:
        if st.session_state.dish_image:
            st.image(st.session_state.dish_image, use_container_width=True)
        else:
            st.markdown(f"<div class='emoji-banner'>{recipe.get('emoji_banner', '🍳🥘🍜')}</div>", unsafe_allow_html=True)

    st.markdown("---")
    st.markdown(
        f"""
        <div class="recipe-card">
            <div class="emoji-banner">{recipe.get('emoji_banner', '🍳🥘🍜✨')}</div>
            <h2 style="text-align:center; color:#fff; margin-top:0;">{recipe.get('title', 'Your Recipe')}</h2>
            <p style="text-align:center; color:#d4d0e0;">{recipe.get('summary', '')}</p>
            <p style="text-align:center;">
                <span class="badge">⏱️ {recipe.get('time_minutes', '?')} min</span>
                <span class="badge">👥 {recipe.get('servings', '?')} servings</span>
                <span class="badge">📍 {recipe.get('style', 'HK')} style</span>
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    shopping_note = recipe.get("shopping_note", "")
    if shopping_note:
        st.markdown(
            f'<div class="shopping-alert">🛒 <strong>Shopping tip:</strong> {shopping_note}</div>',
            unsafe_allow_html=True,
        )

    col_have, col_need = st.columns(2)

    with col_have:
        st.markdown("#### ✅ You have")
        for item in recipe.get("ingredients_have", []):
            st.markdown(f"- **{item.get('item', '')}** — {item.get('amount', '')}")

    with col_need:
        need = recipe.get("ingredients_need", [])
        st.markdown("#### 🛍️ Pick up (if needed)")
        if need:
            for item in need:
                where = item.get("where_to_buy", "local supermarket")
                st.markdown(
                    f"- **{item.get('item', '')}** — {item.get('amount', '')} "
                    f"_(try {where})_"
                )
        else:
            st.success("Nothing extra needed — you're good to go! 🎉")

    st.markdown("#### 👩‍🍳 Steps")
    for step in recipe.get("steps", []):
        tip = step.get("tip")
        tip_html = f"<br><em style='color:#aaa;'>💡 {tip}</em>" if tip else ""
        st.markdown(
            f"**{step.get('step', '')}.** {step.get('instruction', '')}{tip_html}",
            unsafe_allow_html=True,
        )
