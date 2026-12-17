"""Where a cloud's standable deck ends up, ported from Assets/Scripts/Cloud.cs.

Sources (Cloud.cs): SizeOf at line 517 (the art sizes, which match the cloud
sprites at 100 pixels per unit), DeckShape at line 556, Baseline at line 569,
RestPose at line 573 (the stratus stretch and the cumulonimbus offset) and
DeckOf at line 604. A cloud is placed at its spot's position.
"""

SIZE = {
    "Cirrus": (3.2, 0.96),
    "Cumulus": (2.56, 1.76),
    "Stratus": (4.2, 0.84),
    "Nimbus": (3.84, 1.8),
    "Cumulonimbus": (3.0, 3.84),
}

# width share, depth below the top (share of height), thickness (share of height)
DECK = {
    "Cumulus": (0.82, 0.28, 0.51),
    "Stratus": (0.95, 0.36, 0.42),
    "Cirrus": (0.875, 0.40, 0.21),
    "Cumulonimbus": (0.80, 0.065, 0.857),
}


def _offset_y(cloud):
    if cloud == "Cumulonimbus":
        # grows up from the cumulus's base (Baseline + half its own height)
        return -SIZE["Cumulus"][1] * 0.5 + SIZE["Cumulonimbus"][1] * 0.5
    return 0.0


def is_solid(cloud):
    return cloud in DECK


def deck_top(cloud, spot_y):
    """World y of the top of the deck the player stands on."""
    _, height = SIZE[cloud]
    return spot_y + _offset_y(cloud) + height * (0.5 - DECK[cloud][1])


def deck_span(cloud, spot_x, spot_width=0.0):
    """(left, right) world x of the deck. A stratus stretches across its whole spot."""
    width = SIZE[cloud][0] * DECK[cloud][0]
    if cloud == "Stratus" and spot_width > 0:
        width *= max(0.4, spot_width / width)
    return spot_x - width * 0.5, spot_x + width * 0.5


def art_bounds(cloud, spot_x, spot_y, spot_width=0.0):
    """(left, bottom, right, top) of the cloud's art, for drawing previews."""
    w, h = SIZE[cloud]
    if cloud == "Stratus" and spot_width > 0:
        w *= max(0.4, spot_width / (w * DECK[cloud][0]))
    cy = spot_y + _offset_y(cloud)
    return spot_x - w / 2, cy - h / 2, spot_x + w / 2, cy + h / 2


def rain_span(cloud, spot_x, spot_width=0.0):
    """(left, right) world x of the column a raining cloud waters (Cloud.Rain: 85% of the art's width)."""
    w = SIZE[cloud][0]
    if cloud == "Stratus" and spot_width > 0:
        w *= max(0.4, spot_width / (w * DECK[cloud][0]))
    return spot_x - w * 0.85 / 2, spot_x + w * 0.85 / 2
