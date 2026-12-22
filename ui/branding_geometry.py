"""Pure geometry for the hero: preserve proportions and the artwork's safe band."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Rect:
    x: float
    y: float
    w: float
    h: float

# Measured on the chosen hero: satellite, title, and highlighted Iran.
SAFE_TOP = .09
SAFE_BOTTOM = .84
LOGO_SIZE = (160, 44)
FOOTER_SIZE = (112, 42)


def hero_rects(width, height, image_width, image_height):
    """Return source and target rectangles (no stretch). Excess width is backdrop.

    Cropping is vertical only, never removes the logo or the safe vertical band.
    For narrow layouts, the complete image is contained instead.
    """
    if min(width, height, image_width, image_height) <= 0:
        raise ValueError('Positive image and viewport dimensions required')
    scale = min(width / image_width, height / (image_height * (SAFE_BOTTOM - SAFE_TOP)))
    source_h = min(image_height, height / scale)
    # Center around the safe band, constrained to retain the entire band.
    lo = max(0., SAFE_BOTTOM * image_height - source_h)
    hi = max(0., min(SAFE_TOP * image_height, image_height - source_h))
    y = max(lo, min(hi, (image_height - source_h) / 2))
    target_w, target_h = image_width * scale, source_h * scale
    return Rect(0., y, image_width, source_h), Rect((width-target_w)/2, (height-target_h)/2, target_w, target_h)
