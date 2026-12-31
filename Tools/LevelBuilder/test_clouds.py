"""Checks the cloud art: same pixels and colours as the terrain's pack, imported
crisp, and shaped so the player's feet are in cloud wherever the game lets them stand."""
import re

import numpy as np
import pytest
from PIL import Image

import assets
import cloud_geometry
import clouds

CLOUD_CS = clouds.ROOT / "Assets/Scripts/Cloud.cs"
TYPES = ["Cirrus", "Cumulus", "Stratus", "Nimbus", "Cumulonimbus"]
# the ids Cloud.prefab already points at; new ones would leave the prefab with no pictures
GUIDS = {"Cirrus": "4f6ad6d8114c4000aaedebc75a201d6e", "Cumulus": "38ed7914739c40c2a180cc2f070fe6fb",
         "Stratus": "790e3020a80e46a1b89ae9b212de999e", "Nimbus": "3e76e8b5c66f464cb53f70f2274ae807",
         "Cumulonimbus": "9584a1335bb742ce850bb103900e1ae7", "Lightning": "f8d02a875e9847c7a8c4d7b473616ac9"}


def pixels(name):
    return np.asarray(Image.open(clouds.OUT / clouds.FILES[name]).convert("RGBA"))


def meta(name):
    return (clouds.OUT / (clouds.FILES[name] + ".meta")).read_text()


def field(name, key):
    return re.search(r"^ *%s: (.*)$" % key, meta(name), re.M).group(1)


@pytest.mark.parametrize("name", list(clouds.FILES))
def test_file_is_what_the_script_makes(name):
    assert (pixels(name) == np.asarray(clouds.MAKERS[name]())).all(), "run clouds.py"


@pytest.mark.parametrize("name", list(clouds.FILES))
def test_hard_edges_and_few_colours(name):
    a = pixels(name)
    assert set(np.unique(a[..., 3])) == {0, 255}, "soft edges do not match the terrain's pixels"
    colours = {tuple(c) for c in a[a[..., 3] > 0][:, :3]}
    assert len(colours) <= (40 if name == "Cumulonimbus" else 8), "%d colours" % len(colours)


@pytest.mark.parametrize("name", list(clouds.FILES))
def test_no_loose_pixels(name):
    solid = np.pad(pixels(name)[..., 3] > 0, 1)
    beside = sum(np.roll(solid, step, axis).astype(int) for step in (1, -1) for axis in (0, 1))
    corners = sum(np.roll(np.roll(solid, y, 0), x, 1).astype(int) for y in (1, -1) for x in (1, -1))
    assert not (solid & (beside + corners == 0)).any()


@pytest.mark.parametrize("name", list(clouds.FILES))
def test_imported_like_the_terrain(name):
    assert re.search(r"^guid: (\w+)", meta(name), re.M).group(1) == GUIDS[name]
    assert float(field(name, "spritePixelsToUnits")) == assets.TILE_PPU
    assert field(name, "filterMode") == "0"
    assert set(re.findall(r"textureCompression: (\d)", meta(name))) == {"0"}
    assert field(name, "spriteMeshType") == "0", "a repeated sprite needs a full rectangle"
    assert field(name, "spriteMode") == "1", "the prefab points at a single sprite"


@pytest.mark.parametrize("name", TYPES)
def test_shape_the_rules_use_is_fixed_in_code(name):
    """The deck comes from this table and not from the picture, so new art cannot move a platform."""
    body = re.search(r"Vector2 SizeOf\(CloudType type\)(.*?)\n        }\n", CLOUD_CS.read_text(), re.S).group(1)
    assert "bounds" not in body
    w, h = re.search(r"case CloudType\.%s: +return new Vector2\(([\d.]+)f, ([\d.]+)f\);" % name, body).groups()
    assert (float(w), float(h)) == cloud_geometry.SIZE[name]


@pytest.mark.parametrize("name", TYPES)
def test_art_fits_that_shape_without_stretching(name):
    h, w = pixels(name).shape[:2]
    want_w, want_h = (s * clouds.PPU for s in cloud_geometry.SIZE[name])
    assert abs(h - want_h) <= 0.5
    if name != "Stratus":            # a stratus is as long as its spot
        assert abs(w - want_w) <= 0.5


@pytest.mark.parametrize("name", list(cloud_geometry.DECK))
def test_feet_are_in_cloud_all_along_the_deck(name):
    a = clouds.sheet(cloud_geometry.SIZE[name][0]) if name == "Stratus" else pixels(name)
    solid = np.asarray(a)[..., 3] > 0
    h, w = solid.shape
    share, depth, _ = cloud_geometry.DECK[name]
    feet = depth * h
    for x in range(int(np.ceil(w * (1 - share) / 2)) + 1, int(w * (1 + share) / 2) - 1):
        rows = np.nonzero(solid[:, x])[0]
        top = rows[0] if len(rows) else h
        assert top - feet <= 8, "%s: %d pixels of air under the feet at column %d" % (name, top - feet, x)
        assert feet - top <= 14, "%s: the cloud covers the legs at column %d" % (name, x)


def test_types_get_darker_from_fair_to_stormy():
    def light(name):
        a = pixels(name)
        return a[a[..., 3] > 0][:, :3].mean()
    assert light("Cumulus") > light("Stratus") + 15 > light("Nimbus") + 40
    storm = pixels("Cumulonimbus")
    top, base = storm[:30], storm[-30:]
    assert top[top[..., 3] > 0][:, :3].mean() > base[base[..., 3] > 0][:, :3].mean() + 90


PALE_SKIES = [(255, 255, 255), (236, 241, 246), (232, 236, 228), (189, 215, 238)]      # painted clouds and pale sky


@pytest.mark.parametrize("name", ["Cumulus", "Stratus", "Cumulonimbus", "Nimbus"])
def test_edge_shows_against_a_pale_sky(name):
    """The backgrounds have white clouds painted on them; the ones to stand on must not blend in."""
    a = pixels(name).astype(int)
    solid = a[..., 3] > 0
    inside = np.pad(solid, 1)
    clear_beside = np.zeros_like(solid)
    for step, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
        clear_beside |= ~np.roll(inside, step, axis)[1:-1, 1:-1]
    edge = a[solid & clear_beside][:, :3]
    for sky in PALE_SKIES:
        contrast = np.abs(edge - sky).sum(axis=1)
        assert contrast.min() >= 80, "%s: part of the edge is %s against %s" % (name, edge[contrast.argmin()], sky)


def test_stratus_repeats_without_a_seam():
    left, _, right, _ = (int(v) for v in re.findall(r"\w: (\d+)", field("Stratus", "spriteBorder")))
    a = pixels("Stratus")
    middle = a[:, left:a.shape[1] - right]
    assert left == right == clouds.STRATUS_END and middle.shape[1] == clouds.STRATUS_MIDDLE

    def surface(column):
        rows = np.nonzero(column[:, 3])[0]
        return rows[0], rows[-1]
    joins = [(middle[:, -1], middle[:, 0]), (a[:, left - 1], middle[:, 0]), (middle[:, -1], a[:, -right])]
    for one, two in joins:
        (t1, b1), (t2, b2) = surface(one), surface(two)
        assert abs(int(t1) - int(t2)) <= 1 and abs(int(b1) - int(b2)) <= 1


def test_lightning_is_as_long_as_a_strike():
    prefab = (clouds.ROOT / "Assets/Prefabs/Cloud.prefab").read_text()
    reach = float(re.search(r"^  reach: (\S+)", prefab, re.M).group(1))
    assert pixels("Lightning").shape[0] == reach * clouds.PPU
