"""Pure-Python prompt logic for character-consistency nodes.

No ComfyUI imports here: this module is unit-testable standalone and could be
reused outside ComfyUI.

The problem this solves: anime image models routinely drop or mutate a
character's defining traits (hair color, a side braid, a hair ornament, eye
color, outfit) from one generation to the next. Writing the traits once as a
structured profile and composing every prompt from it — with weight-based
trait locking and negative-prompt mutation guards derived from the profile —
keeps the same character recognizable across scenes.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# Common colors used to build "wrong color" negative guards. If the profile
# says brown hair, every other color in this list becomes a negative tag.
HAIR_COLORS = [
    "black", "brown", "blonde", "red", "pink", "blue", "green",
    "purple", "silver", "white", "orange", "grey",
]
EYE_COLORS = [
    "brown", "blue", "green", "red", "purple", "yellow",
    "pink", "grey", "black", "orange",
]

BASE_NEGATIVE_TAGS = [
    "lowres", "bad anatomy", "bad hands", "missing fingers",
    "extra digits", "fewer digits", "worst quality", "low quality",
    "jpeg artifacts", "signature", "watermark", "username", "blurry",
]

BASE_NEGATIVE_NATURAL = (
    "low quality, blurry, deformed hands, extra fingers, missing fingers, "
    "bad anatomy, watermark, signature, text"
)


def _split_list(value: str | list[str] | None) -> list[str]:
    """Accept a comma/newline separated string or a list; return clean items."""
    if value is None:
        return []
    if isinstance(value, list):
        items = value
    else:
        items = []
        for chunk in value.replace("\n", ",").split(","):
            items.append(chunk)
    return [item.strip() for item in items if item and item.strip()]


def _clean(value: str | None) -> str:
    return (value or "").strip()


@dataclass
class CharacterProfile:
    """Structured, reusable description of one character's locked traits."""

    name: str = ""
    hair_color: str = ""
    hair_style: str = ""
    eye_color: str = ""
    outfit: str = ""
    accessories: list[str] = field(default_factory=list)
    features: list[str] = field(default_factory=list)
    art_style: str = ""

    @classmethod
    def from_fields(
        cls,
        name: str = "",
        hair_color: str = "",
        hair_style: str = "",
        eye_color: str = "",
        outfit: str = "",
        accessories: str | list[str] = "",
        features: str | list[str] = "",
        art_style: str = "",
    ) -> "CharacterProfile":
        return cls(
            name=_clean(name),
            hair_color=_clean(hair_color).lower(),
            hair_style=_clean(hair_style),
            eye_color=_clean(eye_color).lower(),
            outfit=_clean(outfit),
            accessories=_split_list(accessories),
            features=_split_list(features),
            art_style=_clean(art_style),
        )

    def identity_traits(self) -> list[str]:
        """Traits that define who the character is (locked hardest)."""
        traits: list[str] = []
        if self.hair_color:
            traits.append(f"{self.hair_color} hair")
        if self.hair_style:
            traits.extend(_split_list(self.hair_style))
        if self.eye_color:
            traits.append(f"{self.eye_color} eyes")
        traits.extend(self.accessories)
        traits.extend(self.features)
        return traits

    def summary(self) -> str:
        parts: list[str] = []
        if self.name:
            parts.append(self.name)
        if self.hair_color or self.hair_style:
            hair = " ".join(p for p in [self.hair_color, self.hair_style] if p)
            parts.append(f"hair: {hair}")
        if self.eye_color:
            parts.append(f"eyes: {self.eye_color}")
        if self.outfit:
            parts.append(f"outfit: {self.outfit}")
        if self.accessories:
            parts.append("accessories: " + ", ".join(self.accessories))
        if self.features:
            parts.append("features: " + ", ".join(self.features))
        if self.art_style:
            parts.append(f"style: {self.art_style}")
        return " | ".join(parts) if parts else "(empty profile)"


def _escape_tag(tag: str) -> str:
    """Escape parentheses so a tag can sit inside (tag:weight) syntax."""
    return tag.replace("(", "\\(").replace(")", "\\)")


def _weighted(tag: str, weight: float) -> str:
    tag = _escape_tag(tag.strip())
    if weight == 1.0:
        return tag
    return f"({tag}:{weight:.2f})"


def _mutation_guards(profile: CharacterProfile) -> list[str]:
    """Negative tags that push back against trait mutation."""
    guards: list[str] = []
    if profile.hair_color:
        guards.extend(
            f"{color} hair" for color in HAIR_COLORS if color != profile.hair_color
        )
    if profile.eye_color:
        guards.extend(
            f"{color} eyes" for color in EYE_COLORS if color != profile.eye_color
        )
    guards.extend(
        [
            "hair color change",
            "inconsistent character",
            "different character",
            "character sheet inconsistency",
        ]
    )
    # If the profile locks a distinctive accessory, guard against it vanishing.
    for accessory in profile.accessories:
        guards.append(f"missing {accessory}")
    return guards


def compose_danbooru(
    profile: CharacterProfile,
    scene: str = "",
    action: str = "",
    expression: str = "",
    camera: str = "",
    lock_strength: float = 1.2,
    extra_positive: str = "",
    extra_negative: str = "",
) -> tuple[str, str]:
    """Compose Danbooru-tag positive/negative prompts with trait locking."""
    positive: list[str] = []
    if profile.art_style:
        positive.extend(_split_list(profile.art_style))
    # Identity traits get the full lock weight; outfit slightly less so scene
    # clothing changes remain possible by lowering lock_strength.
    positive.extend(_weighted(t, lock_strength) for t in profile.identity_traits())
    if profile.outfit:
        outfit_weight = max(1.0, round(lock_strength - 0.1, 2))
        positive.extend(
            _weighted(t, outfit_weight) for t in _split_list(profile.outfit)
        )
    for value in (expression, action, scene, camera):
        positive.extend(_split_list(value))
    positive.extend(_split_list(extra_positive))

    negative = list(BASE_NEGATIVE_TAGS)
    negative.extend(_mutation_guards(profile))
    negative.extend(_split_list(extra_negative))

    return ", ".join(positive), ", ".join(_dedupe(negative))


def compose_natural(
    profile: CharacterProfile,
    scene: str = "",
    action: str = "",
    expression: str = "",
    camera: str = "",
    lock_strength: float = 1.2,
    extra_positive: str = "",
    extra_negative: str = "",
) -> tuple[str, str]:
    """Compose natural-language prompts (SDXL / Flux style) with trait locking."""
    who = profile.name or "a character"
    trait_phrases: list[str] = []
    if profile.hair_color or profile.hair_style:
        hair = " ".join(p for p in [profile.hair_color, profile.hair_style] if p)
        if "hair" not in profile.hair_style:
            hair += " hair"
        trait_phrases.append(_weighted(hair, lock_strength))
    if profile.eye_color:
        trait_phrases.append(_weighted(f"{profile.eye_color} eyes", lock_strength))
    trait_phrases.extend(_weighted(a, lock_strength) for a in profile.accessories)
    trait_phrases.extend(_weighted(f, lock_strength) for f in profile.features)

    sentences: list[str] = []
    style = profile.art_style or "anime illustration"
    lead = f"{style} of {who}"
    if trait_phrases:
        lead += " with " + ", ".join(trait_phrases)
    if profile.outfit:
        lead += f", wearing {_weighted(profile.outfit, max(1.0, round(lock_strength - 0.1, 2)))}"
    sentences.append(lead + ".")

    scene_bits = [b for b in (_clean(expression), _clean(action), _clean(scene)) if b]
    if scene_bits:
        sentences.append(", ".join(scene_bits).capitalize() + ".")
    if _clean(camera):
        sentences.append(_clean(camera).capitalize() + ".")
    if _clean(extra_positive):
        sentences.append(_clean(extra_positive))

    negative_parts = [BASE_NEGATIVE_NATURAL]
    guards = _mutation_guards(profile)
    if guards:
        negative_parts.append(", ".join(guards))
    if _clean(extra_negative):
        negative_parts.append(_clean(extra_negative))

    return " ".join(sentences), ", ".join(negative_parts)


def compose(
    profile: CharacterProfile,
    scene: str = "",
    action: str = "",
    expression: str = "",
    camera: str = "",
    mode: str = "danbooru",
    lock_strength: float = 1.2,
    extra_positive: str = "",
    extra_negative: str = "",
) -> tuple[str, str]:
    """Compose (positive, negative) prompts in the requested mode."""
    if mode == "natural":
        return compose_natural(
            profile, scene, action, expression, camera,
            lock_strength, extra_positive, extra_negative,
        )
    return compose_danbooru(
        profile, scene, action, expression, camera,
        lock_strength, extra_positive, extra_negative,
    )


def compose_variations(
    profile: CharacterProfile,
    variations_text: str,
    mode: str = "danbooru",
    lock_strength: float = 1.2,
    extra_positive: str = "",
    extra_negative: str = "",
) -> list[tuple[str, str]]:
    """One (positive, negative) pair per variation line.

    Each non-empty line is either a scene description, or pipe-separated
    ``scene | action | expression | camera`` (trailing fields optional).
    Blank lines and lines starting with ``#`` are skipped.
    """
    results: list[tuple[str, str]] = []
    for raw_line in (variations_text or "").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        fields = [f.strip() for f in line.split("|")]
        scene = fields[0] if len(fields) > 0 else ""
        action = fields[1] if len(fields) > 1 else ""
        expression = fields[2] if len(fields) > 2 else ""
        camera = fields[3] if len(fields) > 3 else ""
        results.append(
            compose(
                profile, scene, action, expression, camera,
                mode, lock_strength, extra_positive, extra_negative,
            )
        )
    return results


def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out
