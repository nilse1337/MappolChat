"""Settings stored in config.json next to where the program runs."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .minimap import DEFAULT_MARKERS, MarkerColor

DEFAULT_PATH = Path("config.json")


@dataclass
class Config:
    # Part of the window title to look for. Most clients use "MapleStory".
    window_title: str = "MapleStory"
    # Minimap area, in pixels, relative to the top-left of the game window's
    # client area: [x, y, width, height]. Set it with `mappolchat calibrate`.
    minimap_region: list[int] = field(default_factory=lambda: [0, 0, 220, 180])
    # How many times per second to read the minimap.
    reads_per_second: float = 5.0
    # Overrides for marker colours, e.g. {"self": {"rgb": [255, 221, 0], "tolerance": 45}}
    markers: dict[str, dict] = field(default_factory=dict)

    def marker_colors(self) -> dict[str, MarkerColor]:
        colors = dict(DEFAULT_MARKERS)
        for name, spec in self.markers.items():
            base = colors.get(name, MarkerColor((0, 0, 0)))
            colors[name] = MarkerColor(
                tuple(spec.get("rgb", base.rgb)), int(spec.get("tolerance", base.tolerance))
            )
        return colors

    @classmethod
    def load(cls, path: Path = DEFAULT_PATH) -> "Config":
        if not path.exists():
            return cls()
        data = json.loads(path.read_text(encoding="utf-8"))
        known = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
        return cls(**known)

    def save(self, path: Path = DEFAULT_PATH) -> None:
        path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
