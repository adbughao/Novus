import pytest
from pydantic import ValidationError

from app.avatar import AvatarConfig, normalize_avatar


def test_avatar_defaults_and_custom_cyberpunk_fields() -> None:
    cfg = AvatarConfig(
        hair_style="mohawk",
        hair_color="magenta",
        skin_tone="sand",
        eyewear="visor",
        eye_color="cyan",
        outfit="jacket",
        accent="green",
        accessory="headphones",
        bg="neon",
    )
    dumped = cfg.model_dump()
    assert dumped["hair_style"] == "mohawk"
    assert dumped["accessory"] == "headphones"
    assert normalize_avatar(dumped) == dumped


def test_avatar_rejects_invalid_values() -> None:
    with pytest.raises(ValidationError):
        AvatarConfig(hair_style="evil<script>")  # type: ignore[arg-type]
    assert normalize_avatar({"hair_style": "invalid"}) == {}
    assert normalize_avatar(None) == {}
