"""Pure display geometry for recorded geometric look angles (not a link model)."""
import math


def angles(row):
    if len(row) < 10:
        return None
    try:
        az, el = float(row[7]), float(row[8])
    except (ValueError, TypeError):
        return None
    if not math.isfinite(az) or not math.isfinite(el) or not 0 <= el <= 90:
        return None
    return az, el


def polar_xy(az, el):
    r = (90-el)/90
    a = math.radians(az)
    return r*math.sin(a), -r*math.cos(a)


def visible_segments(rows, minimum=0):
    """Split at missing/below-threshold samples; never bridge hidden arcs."""
    segments, current = [], []
    for row in rows:
        a = angles(row)
        if a is None or a[1] < minimum:
            if current:
                segments.append(current)
                current = []
        else:
            current.append(polar_xy(*a))
    if current:
        segments.append(current)
    return segments
