import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from prompt_logic import CharacterProfile, compose, compose_variations


def make_profile():
    return CharacterProfile.from_fields(
        name="Mio",
        hair_color="brown",
        hair_style="long hair, side braid",
        eye_color="brown",
        outfit="white dress, red ribbon",
        accessories="x hair ornament",
        features="mole under eye",
        art_style="anime coloring",
    )


def test_profile_parses_lists():
    p = make_profile()
    assert p.accessories == ["x hair ornament"]
    assert p.features == ["mole under eye"]
    assert "brown hair" in p.identity_traits()
    assert "brown eyes" in p.identity_traits()


def test_summary_mentions_traits():
    s = make_profile().summary()
    assert "Mio" in s and "side braid" in s and "x hair ornament" in s


def test_danbooru_locks_identity_traits():
    pos, _ = compose(make_profile(), scene="classroom", lock_strength=1.2)
    assert "(brown hair:1.20)" in pos
    assert "(x hair ornament:1.20)" in pos
    assert "classroom" in pos
    assert pos.startswith("anime coloring")


def test_danbooru_outfit_locked_slightly_less():
    pos, _ = compose(make_profile(), lock_strength=1.2)
    assert "(white dress:1.10)" in pos


def test_lock_strength_one_means_no_weights():
    pos, _ = compose(make_profile(), lock_strength=1.0)
    assert "(brown hair" not in pos
    assert "brown hair" in pos


def test_negative_guards_wrong_colors():
    _, neg = compose(make_profile())
    assert "blonde hair" in neg
    assert "blue eyes" in neg
    # The correct colors must not be guarded against.
    assert "brown hair" not in neg
    assert "brown eyes" not in neg


def test_negative_guards_missing_accessory():
    _, neg = compose(make_profile())
    assert "missing x hair ornament" in neg
    assert "inconsistent character" in neg


def test_natural_mode_sentence():
    pos, neg = compose(
        make_profile(), scene="on a sunset beach", action="holding a cicada",
        mode="natural", lock_strength=1.2,
    )
    assert pos.startswith("anime coloring of Mio with")
    assert "(brown long hair, side braid:1.20)" in pos
    assert "Holding a cicada" in pos
    assert "blonde hair" in neg


def test_extra_prompts_appended():
    pos, neg = compose(
        make_profile(), extra_positive="masterpiece", extra_negative="nsfw"
    )
    assert pos.endswith("masterpiece")
    assert neg.endswith("nsfw")


def test_empty_profile_still_composes():
    pos, neg = compose(CharacterProfile(), scene="forest")
    assert pos == "forest"
    assert "lowres" in neg


def test_parentheses_escaped_in_weighted_tags():
    p = CharacterProfile.from_fields(accessories="ribbon (red)")
    pos, _ = compose(p, lock_strength=1.2)
    assert "(ribbon \\(red\\):1.20)" in pos


def test_variations_one_prompt_per_line():
    pairs = compose_variations(
        make_profile(),
        "classroom | reading | gentle smile\n"
        "# comment line\n"
        "\n"
        "beach | holding a cicada\n"
        "rooftop\n",
    )
    assert len(pairs) == 3
    for pos, _ in pairs:
        assert "(brown hair:1.20)" in pos
    assert "reading" in pairs[0][0]
    assert "gentle smile" in pairs[0][0]
    assert "beach" in pairs[1][0]
    assert "rooftop" in pairs[2][0]


def test_variations_empty_input():
    assert compose_variations(make_profile(), "") == []
    assert compose_variations(make_profile(), "# only comments\n") == []


def test_negative_deduped():
    _, neg = compose(make_profile(), extra_negative="lowres, blurry")
    tags = [t.strip() for t in neg.split(",")]
    assert tags.count("lowres") == 1
    assert tags.count("blurry") == 1
