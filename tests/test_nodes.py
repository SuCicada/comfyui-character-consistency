import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nodes import CharacterProfileNode, CharacterPromptComposerNode, CharacterVariationNode
from prompt_logic import CharacterProfile


def build_profile():
    return CharacterProfileNode().build(
        name="Mio",
        hair_color="brown",
        hair_style="long hair, side braid",
        eye_color="brown",
        outfit="white dress, red ribbon",
        accessories="x hair ornament",
        features="mole under eye",
        art_style="anime coloring",
    )


def test_profile_node_returns_profile_and_summary():
    profile, summary = build_profile()
    assert isinstance(profile, CharacterProfile)
    assert profile.name == "Mio"
    assert profile.hair_color == "brown"
    assert profile.hair_style == "long hair, side braid"
    assert profile.eye_color == "brown"
    assert profile.outfit == "white dress, red ribbon"
    assert profile.accessories == ["x hair ornament"]
    assert profile.features == ["mole under eye"]
    assert profile.art_style == "anime coloring"
    for trait in (
        "Mio", "brown", "side braid", "white dress", "red ribbon",
        "x hair ornament", "mole under eye", "anime coloring",
    ):
        assert trait in summary


@pytest.mark.parametrize(
    "mode, locked_hair",
    [
        ("danbooru", "(brown hair:1.30)"),
        ("natural", "(brown long hair, side braid:1.30)"),
    ],
)
def test_composer_node_returns_positive_and_negative(mode, locked_hair):
    profile, _ = build_profile()
    positive, negative = CharacterPromptComposerNode().compose(
        profile, mode, 1.3,
        scene="classroom",
        action="reading",
        expression="gentle smile",
        camera="upper body",
        extra_positive="masterpiece",
        extra_negative="watermark",
    )
    assert locked_hair in positive
    assert "(brown eyes:1.30)" in positive
    assert "(x hair ornament:1.30)" in positive
    for text in ("classroom", "reading", "gentle smile", "upper body", "masterpiece"):
        assert text in positive.lower()

    assert "blonde hair" in negative
    assert "blue eyes" in negative
    assert "missing x hair ornament" in negative
    assert "watermark" in negative
    assert "brown hair" not in negative
    assert "brown eyes" not in negative
    assert "watermark" not in positive
    assert "masterpiece" not in negative


def test_variation_node_returns_one_positive_per_line_and_shared_negative():
    profile, _ = build_profile()
    positives, negative, count = CharacterVariationNode().variations(
        profile, "danbooru", 1.3,
        "classroom | reading | gentle smile | upper body\n"
        "  # comment\n"
        " \t\n"
        "beach | holding a book\n"
        "rooftop\n",
        extra_positive="masterpiece",
        extra_negative="watermark",
    )
    lines = positives.splitlines()
    assert count == len(lines) == 3
    for line, scene in zip(lines, ("classroom", "beach", "rooftop")):
        assert scene in line
        assert "(brown hair:1.30)" in line
        assert "masterpiece" in line
    assert "reading" in lines[0]
    assert "gentle smile" in lines[0]
    assert "upper body" in lines[0]
    assert "holding a book" in lines[1]
    _, expected_negative = CharacterPromptComposerNode().compose(
        profile, "danbooru", 1.3, "classroom", "reading",
        "gentle smile", "upper body", "masterpiece", "watermark",
    )
    assert negative == expected_negative
    assert "\n" not in negative


@pytest.mark.parametrize("variations", ["", " \t\n ", "  # comment\n# another\n"])
def test_variation_node_returns_empty_outputs_without_scenes(variations):
    profile, _ = build_profile()
    assert CharacterVariationNode().variations(
        profile, "danbooru", 1.3, variations,
        extra_positive="masterpiece", extra_negative="watermark",
    ) == ("", "", 0)
