import numpy as np
import pytest

from mappolchat.config import Config
from mappolchat.minimap import (
    MarkerColor,
    find_blobs,
    fingerprint,
    hamming,
    read_minimap,
    same_map,
)

YELLOW = (255, 221, 68)
RED = (244, 0, 0)
BLUE = (0, 140, 255)


def terrain(seed: int, w: int = 160, h: int = 100) -> np.ndarray:
    """A fake minimap: dark background with a few grey platforms."""
    rng = np.random.default_rng(seed)
    img = np.full((h, w, 3), 30, dtype=np.uint8)
    for _ in range(6):
        y = int(rng.integers(10, h - 5))
        x0 = int(rng.integers(0, w - 40))
        img[y : y + 3, x0 : x0 + int(rng.integers(20, 40))] = 150
    return img


def dot(img: np.ndarray, x: int, y: int, color, r: int = 2) -> None:
    img[y - r : y + r + 1, x - r : x + r + 1] = color


def test_finds_my_dot_and_relative_position():
    img = terrain(1)
    dot(img, 40, 50, YELLOW)
    reading = read_minimap(img)
    assert reading.my_position == pytest.approx((40, 50))
    rx, ry = reading.my_relative_position
    assert rx == pytest.approx(40 / 159)
    assert ry == pytest.approx(50 / 99)


def test_no_dot_means_no_position():
    reading = read_minimap(terrain(1))
    assert reading.me is None
    assert reading.my_relative_position is None


def test_counts_other_players_and_party():
    img = terrain(2)
    dot(img, 20, 20, YELLOW)
    dot(img, 60, 30, RED)
    dot(img, 100, 70, RED)
    dot(img, 130, 40, BLUE)
    reading = read_minimap(img)
    assert len(reading.others) == 2
    assert len(reading.party) == 1
    assert sorted((round(b.x), round(b.y)) for b in reading.others) == [(60, 30), (100, 70)]


def test_ignores_single_pixel_noise_and_large_areas():
    mask = np.zeros((50, 50), dtype=bool)
    mask[5, 5] = True  # noise
    mask[20:40, 20:40] = True  # 400 px, too big for a dot
    mask[10:13, 40:43] = True  # a real dot
    blobs = find_blobs(mask, min_size=2, max_size=200)
    assert len(blobs) == 1
    assert (blobs[0].x, blobs[0].y) == (41, 11)


def test_tolerance_handles_slightly_off_colours():
    img = terrain(3)
    dot(img, 70, 40, (240, 205, 90))
    assert read_minimap(img).me is not None


def test_fingerprint_same_map_with_players_moving():
    a = terrain(4)
    b = terrain(4)
    dot(a, 30, 30, YELLOW)
    dot(a, 90, 60, RED)
    dot(b, 120, 20, YELLOW)
    ra, rb = read_minimap(a), read_minimap(b)
    assert same_map(ra.fingerprint, rb.fingerprint)


def test_fingerprint_differs_between_maps():
    distances = [hamming(fingerprint(terrain(10)), fingerprint(terrain(s))) for s in range(11, 20)]
    assert min(distances) > 6


def test_config_marker_override(tmp_path):
    path = tmp_path / "config.json"
    cfg = Config(markers={"self": {"rgb": [200, 100, 50], "tolerance": 10}})
    cfg.save(path)
    loaded = Config.load(path)
    assert loaded.marker_colors()["self"] == MarkerColor((200, 100, 50), 10)
    img = terrain(5)
    dot(img, 50, 50, (200, 100, 50))
    assert read_minimap(img, loaded.marker_colors()).my_position == pytest.approx((50, 50))


def test_real_free_market_entrance_screenshot():
    from pathlib import Path

    from PIL import Image

    path = Path(__file__).parent / "fixtures" / "free_market_entrance.png"
    full = np.asarray(Image.open(path).convert("RGB"))
    # Calibrated region: the map picture only, without the title and frame.
    img = full[96:222, 8:246]
    reading = read_minimap(img)
    # The yellow ball (me) sits bottom right, at about (191, 186) in the full image.
    assert reading.my_position == pytest.approx((191 - 8, 186 - 96), abs=1.5)
    # 14 red players, counted by hand: two overlapping pairs and one half
    # hidden behind the portal ring.
    assert len(reading.others) == 14
    assert len(reading.portals) == 1
