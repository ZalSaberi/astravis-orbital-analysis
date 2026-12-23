"""Full-bleed banner crop, with a right-biased Iran focal point."""
from .branding_geometry import Rect


def cover_rect(width, height, image_width, image_height):
    """Return a source rectangle matching the viewport aspect, without stretching."""
    if min(width, height, image_width, image_height) <= 0:
        raise ValueError('Positive image and viewport dimensions required')
    scale = max(width / image_width, height / image_height)
    sw = min(image_width, width / scale)
    sh = min(image_height, height / scale)
    # Keep Iran near the right side; prefer the central latitude band when wide.
    x = max(0., min(image_width - sw, .74 * image_width - .72 * sw))
    y = max(0., min(image_height - sh, .49 * image_height - .49 * sh))
    return Rect(x, y, sw, sh)
