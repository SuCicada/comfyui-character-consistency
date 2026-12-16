"""ComfyUI node definitions for character-consistency prompt composition."""

from __future__ import annotations

try:
    from .prompt_logic import CharacterProfile, compose, compose_variations
except ImportError:  # imported outside a package context (e.g. tests)
    from prompt_logic import CharacterProfile, compose, compose_variations

CATEGORY = "character consistency"
MODES = ["danbooru", "natural"]


def _string(default: str = "", multiline: bool = False, tooltip: str = "") -> dict:
    spec: dict = {"default": default, "multiline": multiline}
    if tooltip:
        spec["tooltip"] = tooltip
    return spec


class CharacterProfileNode:
    """Define a character once; reuse the locked traits in every prompt."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "name": ("STRING", _string(tooltip="Character name (optional, used in natural mode).")),
                "hair_color": ("STRING", _string(tooltip="e.g. brown. Drives wrong-color negative guards.")),
                "hair_style": ("STRING", _string(tooltip="e.g. long hair, side braid.")),
                "eye_color": ("STRING", _string(tooltip="e.g. brown. Drives wrong-color negative guards.")),
                "outfit": ("STRING", _string(multiline=True, tooltip="Comma-separated outfit tags.")),
                "accessories": ("STRING", _string(multiline=True, tooltip="Comma-separated, e.g. x hair ornament, red ribbon.")),
                "features": ("STRING", _string(multiline=True, tooltip="Distinguishing features, comma-separated, e.g. mole under eye, ahoge.")),
                "art_style": ("STRING", _string(tooltip="e.g. anime coloring, cel shading.")),
            }
        }

    RETURN_TYPES = ("CHARACTER_PROFILE", "STRING")
    RETURN_NAMES = ("profile", "summary")
    FUNCTION = "build"
    CATEGORY = CATEGORY
    DESCRIPTION = (
        "Define a character's locked traits once (hair, eyes, outfit, "
        "accessories, features) and feed the profile into the composer or "
        "variation nodes so every generation keeps the same character."
    )

    def build(self, name, hair_color, hair_style, eye_color, outfit,
              accessories, features, art_style):
        profile = CharacterProfile.from_fields(
            name=name,
            hair_color=hair_color,
            hair_style=hair_style,
            eye_color=eye_color,
            outfit=outfit,
            accessories=accessories,
            features=features,
            art_style=art_style,
        )
        return (profile, profile.summary())


class CharacterPromptComposerNode:
    """Compose positive/negative prompts from a profile plus scene inputs."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "profile": ("CHARACTER_PROFILE",),
                "mode": (MODES, {"default": "danbooru", "tooltip": "Danbooru tags for anime checkpoints; natural language for SDXL/Flux."}),
                "lock_strength": ("FLOAT", {"default": 1.2, "min": 0.8, "max": 1.6, "step": 0.05, "tooltip": "Weight applied to identity traits. 1.0 = no locking; 1.15-1.3 is a good range."}),
                "scene": ("STRING", _string(multiline=True, tooltip="Where: e.g. classroom, sunset beach.")),
                "action": ("STRING", _string(multiline=True, tooltip="Doing what: e.g. holding a cicada, reading.")),
                "expression": ("STRING", _string(tooltip="e.g. gentle smile, looking at viewer.")),
                "camera": ("STRING", _string(tooltip="e.g. upper body, close-up, from side.")),
            },
            "optional": {
                "extra_positive": ("STRING", _string(multiline=True)),
                "extra_negative": ("STRING", _string(multiline=True)),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("positive", "negative")
    FUNCTION = "compose"
    CATEGORY = CATEGORY
    DESCRIPTION = (
        "Build positive and negative prompts from a character profile. "
        "Identity traits are weight-locked; the negative prompt automatically "
        "guards against trait mutation (wrong hair/eye color, missing "
        "accessories, inconsistent character)."
    )

    def compose(self, profile, mode, lock_strength, scene, action,
                expression, camera, extra_positive="", extra_negative=""):
        positive, negative = compose(
            profile,
            scene=scene,
            action=action,
            expression=expression,
            camera=camera,
            mode=mode,
            lock_strength=lock_strength,
            extra_positive=extra_positive,
            extra_negative=extra_negative,
        )
        return (positive, negative)


class CharacterVariationNode:
    """Batch of prompts: same locked character, many scenes."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "profile": ("CHARACTER_PROFILE",),
                "mode": (MODES, {"default": "danbooru"}),
                "lock_strength": ("FLOAT", {"default": 1.2, "min": 0.8, "max": 1.6, "step": 0.05}),
                "variations": ("STRING", _string(
                    multiline=True,
                    tooltip="One variation per line: scene | action | expression | camera (trailing fields optional). Lines starting with # are skipped.",
                )),
            },
            "optional": {
                "extra_positive": ("STRING", _string(multiline=True)),
                "extra_negative": ("STRING", _string(multiline=True)),
            },
        }

    RETURN_TYPES = ("STRING", "STRING", "INT")
    RETURN_NAMES = ("positive_prompts", "negative_prompt", "count")
    FUNCTION = "variations"
    CATEGORY = CATEGORY
    DESCRIPTION = (
        "Generate a consistent multi-scene prompt set from one profile. "
        "Positive prompts come out one per line (feed into a batch/queue "
        "workflow); the shared negative prompt is emitted once."
    )

    def variations(self, profile, mode, lock_strength, variations,
                   extra_positive="", extra_negative=""):
        pairs = compose_variations(
            profile,
            variations,
            mode=mode,
            lock_strength=lock_strength,
            extra_positive=extra_positive,
            extra_negative=extra_negative,
        )
        positives = "\n".join(p for p, _ in pairs)
        negative = pairs[0][1] if pairs else ""
        return (positives, negative, len(pairs))


NODE_CLASS_MAPPINGS = {
    "CharacterProfile": CharacterProfileNode,
    "CharacterPromptComposer": CharacterPromptComposerNode,
    "CharacterVariation": CharacterVariationNode,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "CharacterProfile": "Character Profile",
    "CharacterPromptComposer": "Character Prompt Composer",
    "CharacterVariation": "Character Variations (batch)",
}
