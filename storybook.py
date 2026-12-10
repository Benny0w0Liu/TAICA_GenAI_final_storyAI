"""Colab-ready functions for generating and laying out AI picture books."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any, Sequence

from PIL import Image, ImageDraw, ImageFont

LOGGER = logging.getLogger(__name__)

DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"
SD15_MODEL = "stable-diffusion-v1-5/stable-diffusion-v1-5"
SDXL_MODEL = "stabilityai/stable-diffusion-xl-base-1.0"


def _get_groq_client(api_key: str | None = None) -> Any:
    key = api_key or os.getenv("GROQ_API_KEY")
    if not key:
        raise ValueError(
            "Missing Groq API key. Set GROQ_API_KEY or pass api_key explicitly."
        )
    try:
        from groq import Groq
    except ImportError as exc:
        raise ImportError("Install the Groq SDK with `pip install groq`.") from exc
    return Groq(api_key=key)


def _validate_story(story: dict[str, Any]) -> list[dict[str, Any]]:
    if not isinstance(story, dict):
        raise TypeError("story must be a dictionary.")
    if not str(story.get("title", "")).strip():
        raise ValueError("The story must include a non-empty title.")
    if not str(story.get("cover_prompt", "")).strip():
        raise ValueError("The story must include a non-empty cover_prompt.")
    pages = story.get("pages")
    if not isinstance(pages, list) or not pages:
        raise ValueError("The story must include a non-empty pages list.")
    for index, page in enumerate(pages, start=1):
        if not isinstance(page, dict):
            raise ValueError(f"Page {index} must be a dictionary.")
        if not str(page.get("text", "")).strip():
            raise ValueError(f"Page {index} must include non-empty text.")
        if not str(page.get("illustration_prompt", "")).strip():
            raise ValueError(f"Page {index} must include an illustration_prompt.")
    return pages


def generate_story(
    theme: str,
    protagonist: str,
    style: str,
    page_count: int = 6,
    *,
    api_key: str | None = None,
    model: str = DEFAULT_GROQ_MODEL,
) -> dict[str, Any]:
    """Generate a structured story and English illustration prompts with Groq."""
    for label, value in (
        ("theme", theme),
        ("protagonist", protagonist),
        ("style", style),
    ):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{label} must be a non-empty string.")
    if not isinstance(page_count, int) or isinstance(page_count, bool):
        raise TypeError("page_count must be an integer.")
    if not 1 <= page_count <= 20:
        raise ValueError("page_count must be between 1 and 20.")

    client = _get_groq_client(api_key)
    prompt = f"""
Create a picture-book story using the user's settings below.
Return only a valid JSON object with this exact structure:
{{
  "title": "story title",
  "summary": "one-paragraph summary",
  "characters": [
    {{"name": "character name", "appearance": "fixed visual description in English",
     "personality": "short personality description"}}
  ],
  "illustration_style": "concise illustration style description in English",
  "cover_prompt": "English image prompt for a cover illustration, without lettering",
  "pages": [
    {{"page_number": 1, "text": "short page text",
     "illustration_prompt": "English image prompt for this page"}}
  ]
}}
Requirements:
- Write the title, summary, character names and personalities, and page text in Traditional Chinese.
- Write character appearance, illustration_style, and image prompts in English.
- Return exactly {page_count} pages, numbered from 1.
- Keep each page text short, child-friendly, and suitable for reading aloud.
- Include a clear beginning, development, and satisfying ending.
- Make every image prompt English, visual, and free of written words or lettering.
- Keep character appearance and illustration style consistent in every prompt.

Theme: {theme.strip()}
Protagonist: {protagonist.strip()}
Story and illustration style: {style.strip()}
"""
    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "You create coherent, child-friendly picture books.",
            },
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.7,
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("Groq returned an empty story response.")
    try:
        story = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError("Groq returned invalid JSON for the story.") from exc

    pages = _validate_story(story)
    if len(pages) != page_count:
        raise ValueError(
            f"Groq returned {len(pages)} pages; exactly {page_count} were requested."
        )
    if not str(story.get("illustration_style", "")).strip():
        raise ValueError("The story must include an English illustration_style.")
    characters = story.get("characters")
    if not isinstance(characters, list) or not characters:
        raise ValueError("The story must include at least one character.")
    for page_number, page in enumerate(pages, start=1):
        page["page_number"] = page_number
    return story


def _load_diffusion_pipeline(model_id: str) -> Any:
    try:
        import torch
        from diffusers import StableDiffusionPipeline, StableDiffusionXLPipeline
    except ImportError as exc:
        raise ImportError(
            "Install the image-generation dependencies with "
            "`pip install diffusers transformers accelerate safetensors`."
        ) from exc

    pipeline_class = StableDiffusionXLPipeline
    if "xl" not in model_id.lower():
        pipeline_class = StableDiffusionPipeline
    pipeline = pipeline_class.from_pretrained(
        model_id,
        torch_dtype=torch.float16,
        use_safetensors=True,
    )
    pipeline = pipeline.to("cuda")
    pipeline.enable_attention_slicing()
    return pipeline


def generate_illustrations(
    story: dict[str, Any],
    output_dir: str | Path = "storybook_output",
    *,
    model_id: str | None = None,
    pipeline: Any = None,
    steps: int = 25,
    guidance_scale: float = 7.5,
    seed: int | None = None,
) -> list[Path]:
    """Generate a cover and one illustration per story page using a Colab GPU."""
    pages = _validate_story(story)
    if not isinstance(steps, int) or steps < 1:
        raise ValueError("steps must be a positive integer.")
    if pipeline is None:
        try:
            import torch
        except ImportError as exc:
            raise ImportError("Install PyTorch in the Colab runtime first.") from exc
        if not torch.cuda.is_available():
            raise RuntimeError(
                "A CUDA GPU is required for illustration generation. "
                "In Colab, select Runtime > Change runtime type > GPU."
            )
        vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3)
        selected_model = model_id or (SDXL_MODEL if vram_gb >= 20 else SD15_MODEL)
        try:
            pipeline = _load_diffusion_pipeline(selected_model)
        except ImportError:
            raise
        except Exception as first_error:
            if selected_model == SD15_MODEL:
                raise RuntimeError(
                    f"Could not load the Stable Diffusion 1.5 model "
                    f"({selected_model})."
                ) from first_error
            LOGGER.warning(
                "Could not load %s; trying the lighter Stable Diffusion 1.5 model: %s",
                selected_model,
                first_error,
            )
            try:
                pipeline = _load_diffusion_pipeline(SD15_MODEL)
                selected_model = SD15_MODEL
            except Exception as fallback_error:
                raise RuntimeError(
                    "Could not load the selected image model or the Stable "
                    "Diffusion 1.5 fallback."
                ) from fallback_error
        width = height = 1024 if "xl" in selected_model.lower() else 512
        generator_device = "cuda"
    else:
        selected_model = model_id or "custom pipeline"
        width = height = 1024 if "xl" in selected_model.lower() else 512
        generator_device = "cuda"

    character_descriptions = [
        str(character.get("appearance", "")).strip()
        for character in story.get("characters", [])
        if isinstance(character, dict) and character.get("appearance")
    ]
    character_prefix = "; ".join(character_descriptions)
    style = str(story.get("illustration_style", "")).strip()
    image_prompts = [
        str(story["cover_prompt"]),
        *(str(page["illustration_prompt"]) for page in pages),
    ]
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    image_paths: list[Path] = []

    for index, image_prompt in enumerate(image_prompts):
        prompt_parts = [image_prompt]
        if character_prefix:
            prompt_parts.append(f"Consistent character appearance: {character_prefix}")
        if style:
            prompt_parts.append(f"Consistent art style: {style}")
        prompt_parts.append("children's picture book illustration, no text, no lettering")

        call_options: dict[str, Any] = {
            "prompt": ", ".join(prompt_parts),
            "num_inference_steps": steps,
            "guidance_scale": guidance_scale,
            "width": width,
            "height": height,
        }
        if seed is not None:
            import torch

            call_options["generator"] = torch.Generator(
                device=generator_device
            ).manual_seed(seed + index)
        result = pipeline(**call_options)
        if not getattr(result, "images", None):
            raise RuntimeError(f"The image model returned no image for item {index}.")
        filename = "cover.png" if index == 0 else f"page_{index:02d}.png"
        image_path = destination / filename
        result.images[0].save(image_path)
        image_paths.append(image_path)

    LOGGER.info("Generated %s illustrations with %s.", len(image_paths), selected_model)
    return image_paths


def _find_font(
    font_path: str | Path | None,
    font_size: int,
    text: str,
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if font_path is not None:
        path = Path(font_path)
        if not path.is_file():
            raise FileNotFoundError(f"Font file not found: {path}")
        return ImageFont.truetype(str(path), font_size)

    candidates = (
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJKtc-Regular.otf",
        "C:/Windows/Fonts/msjh.ttc",
        "C:/Windows/Fonts/mingliu.ttc",
    )
    for candidate in candidates:
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, font_size)
    if any(ord(character) > 127 for character in text):
        raise FileNotFoundError(
            "A Traditional Chinese font was not found. In Colab run "
            "`!apt-get -qq install fonts-noto-cjk`, then restart the runtime, "
            "or pass a CJK font path with font_path."
        )
    return ImageFont.load_default(size=font_size)


def _wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    max_width: int,
) -> list[str]:
    lines: list[str] = []
    for paragraph in text.splitlines() or [""]:
        line = ""
        for character in paragraph:
            candidate = line + character
            if line and draw.textlength(candidate, font=font) > max_width:
                lines.append(line.rstrip())
                line = character.lstrip()
            else:
                line = candidate
        lines.append(line)
    return lines


def _compose_page(
    illustration_path: str | Path,
    text: str,
    page_size: tuple[int, int],
    font_path: str | Path | None,
    *,
    title: bool = False,
) -> Image.Image:
    width, height = page_size
    canvas = Image.new("RGB", page_size, "white")
    draw = ImageDraw.Draw(canvas)
    image_bottom = int(height * (0.72 if title else 0.68))
    with Image.open(illustration_path) as source:
        illustration = source.convert("RGB")
        illustration.thumbnail((width, image_bottom), Image.Resampling.LANCZOS)
        x = (width - illustration.width) // 2
        y = (image_bottom - illustration.height) // 2
        canvas.paste(illustration, (x, y))

    text_area = text.strip()
    base_size = max(18, int(height * (0.075 if title else 0.038)))
    minimum_size = max(14, int(base_size * 0.65))
    text_top = image_bottom + int(height * 0.035)
    text_bottom = height - int(height * 0.04)
    max_width = int(width * 0.86)
    for font_size in range(base_size, minimum_size - 1, -2):
        font = _find_font(font_path, font_size, text_area)
        lines = _wrap_text(draw, text_area, font, max_width)
        line_height = font_size * (1.3 if title else 1.45)
        total_height = len(lines) * line_height
        if total_height <= text_bottom - text_top:
            break
    else:
        raise ValueError(
            "Page text does not fit the selected page size. Shorten the text "
            "or increase page_size."
        )

    y = text_top + (text_bottom - text_top - total_height) / 2
    for line in lines:
        draw.text((width / 2, y), line, fill="#202020", font=font, anchor="mt")
        y += line_height
    return canvas


def create_picture_book(
    story: dict[str, Any],
    illustration_paths: Sequence[str | Path],
    output_dir: str | Path = "storybook_output",
    *,
    page_size: tuple[int, int] = (1024, 1024),
    font_path: str | Path | None = None,
) -> dict[str, Any]:
    """Compose the cover and story pages and save PNGs, a PDF, and story JSON."""
    pages = _validate_story(story)
    if len(illustration_paths) != len(pages) + 1:
        raise ValueError(
            f"Expected {len(pages) + 1} illustrations (cover plus pages), "
            f"received {len(illustration_paths)}."
        )
    if (
        len(page_size) != 2
        or not all(
            isinstance(dimension, int) and dimension > 0
            for dimension in page_size
        )
    ):
        raise ValueError("page_size must contain two positive integers.")
    for path in illustration_paths:
        if not Path(path).is_file():
            raise FileNotFoundError(f"Illustration file not found: {path}")

    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    images = [
        _compose_page(
            illustration_paths[0],
            str(story["title"]),
            page_size,
            font_path,
            title=True,
        )
    ]
    for index, page in enumerate(pages, start=1):
        images.append(
            _compose_page(
                illustration_paths[index],
                str(page["text"]),
                page_size,
                font_path,
            )
        )

    page_image_paths = []
    for index, image in enumerate(images):
        name = "book_cover.png" if index == 0 else f"book_page_{index:02d}.png"
        path = destination / name
        image.save(path, format="PNG")
        page_image_paths.append(path)

    pdf_path = destination / "storybook.pdf"
    images[0].save(
        pdf_path,
        "PDF",
        save_all=True,
        append_images=images[1:],
        resolution=150.0,
    )
    story_path = destination / "story.json"
    with story_path.open("w", encoding="utf-8") as file:
        json.dump(story, file, ensure_ascii=False, indent=2)

    return {
        "pdf": pdf_path,
        "story_json": story_path,
        "pages": page_image_paths,
    }
