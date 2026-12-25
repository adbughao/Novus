"""Validated cyberpunk pixel avatar configuration."""
from typing import Literal

from pydantic import BaseModel

HairStyle = Literal["spiky", "mohawk", "bob", "long", "undercut", "dreads", "none"]
HairColor = Literal["midnight", "cyan", "magenta", "green", "violet", "amber", "silver", "crimson"]
SkinTone = Literal["porcelain", "warm", "sand", "honey", "umber", "espresso"]
Eyewear = Literal["eyes", "visor", "shades", "scanner", "goggles"]
EyeColor = Literal["cyan", "magenta", "green", "amber", "violet", "crimson"]
Outfit = Literal["jacket", "hoodie", "vest", "coat"]
Accent = Literal["cyan", "magenta", "green", "amber", "violet", "crimson"]
Accessory = Literal["none", "headphones", "mask", "earpiece", "collar"]
Backdrop = Literal["none", "grid", "neon", "halo"]


class AvatarConfig(BaseModel):
    hair_style: HairStyle = "spiky"
    hair_color: HairColor = "cyan"
    skin_tone: SkinTone = "warm"
    eyewear: Eyewear = "visor"
    eye_color: EyeColor = "cyan"
    outfit: Outfit = "jacket"
    accent: Accent = "cyan"
    accessory: Accessory = "none"
    bg: Backdrop = "grid"


def normalize_avatar(raw: dict | None) -> dict:
    if not isinstance(raw, dict):
        return {}
    try:
        return AvatarConfig.model_validate(raw).model_dump()
    except Exception:
        return {}
