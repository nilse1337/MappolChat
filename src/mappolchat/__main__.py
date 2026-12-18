"""Command line entry point.

    mappolchat calibrate        drag a rectangle around the minimap once
    mappolchat watch            print your position on the minimap, live
    mappolchat snapshot         save the current minimap to screenshots/
    mappolchat read FILE.png    read a saved minimap image (for testing)
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

from .config import DEFAULT_PATH, Config
from .minimap import MinimapReading, read_minimap


def describe(reading: MinimapReading) -> str:
    rel = reading.my_relative_position
    me = "niet gevonden" if rel is None else f"x={rel[0]:.3f} y={rel[1]:.3f}"
    return (
        f"ik: {me} | andere spelers: {len(reading.others)} | party: {len(reading.party)}"
        f" | portals: {len(reading.portals)} | map: {reading.fingerprint:016x}"
    )


def cmd_calibrate(cfg: Config, path: Path) -> int:
    from .calibrate import pick_region
    from .capture import MinimapGrabber

    grabber = MinimapGrabber(cfg.window_title, cfg.minimap_region)
    window = grabber.grab_window()
    if window is None:
        print(f"Geen venster gevonden met '{cfg.window_title}' in de titel. Staat MapleStory open?")
        return 1
    region = pick_region(window)
    if region is None:
        print("Geannuleerd, niets opgeslagen.")
        return 1
    cfg.minimap_region = region
    cfg.save(path)
    print(f"Minimap-gebied opgeslagen in {path}: {region}")
    return 0


def cmd_watch(cfg: Config) -> int:
    from .capture import MinimapGrabber

    grabber = MinimapGrabber(cfg.window_title, cfg.minimap_region)
    colors = cfg.marker_colors()
    delay = 1.0 / max(cfg.reads_per_second, 0.5)
    print("Bezig met uitlezen. Stop met Ctrl+C.")
    try:
        while True:
            img = grabber.grab()
            if img is None:
                print("MapleStory-venster niet gevonden...", end="\r")
            else:
                print(describe(read_minimap(img, colors)).ljust(100), end="\r")
            time.sleep(delay)
    except KeyboardInterrupt:
        print()
    return 0


def cmd_snapshot(cfg: Config) -> int:
    from .capture import MinimapGrabber

    grabber = MinimapGrabber(cfg.window_title, cfg.minimap_region)
    out = Path("screenshots")
    out.mkdir(exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    window = grabber.grab_window()
    minimap = grabber.grab()
    if window is None or minimap is None:
        print("MapleStory-venster niet gevonden.")
        return 1
    Image.fromarray(window).save(out / f"venster-{stamp}.png")
    Image.fromarray(minimap).save(out / f"minimap-{stamp}.png")
    print(f"Opgeslagen in {out.resolve()}")
    return 0


def cmd_read(cfg: Config, file: Path) -> int:
    img = np.asarray(Image.open(file).convert("RGB"))
    print(describe(read_minimap(img, cfg.marker_colors())))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mappolchat")
    parser.add_argument("--config", type=Path, default=DEFAULT_PATH)
    parser.add_argument("--no-update", action="store_true", help="niet automatisch updaten")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("calibrate", help="minimap-gebied aanwijzen")
    sub.add_parser("watch", help="positie live tonen")
    sub.add_parser("snapshot", help="minimap opslaan als plaatje")
    read = sub.add_parser("read", help="een opgeslagen minimap-plaatje uitlezen")
    read.add_argument("file", type=Path)
    args = parser.parse_args(argv)

    if not args.no_update:
        from .update import self_update

        if self_update():
            print("Nieuwe versie binnengehaald. Start het commando opnieuw.")
            return 0

    cfg = Config.load(args.config)
    if args.command == "calibrate":
        return cmd_calibrate(cfg, args.config)
    if args.command == "watch":
        return cmd_watch(cfg)
    if args.command == "snapshot":
        return cmd_snapshot(cfg)
    return cmd_read(cfg, args.file)


if __name__ == "__main__":
    sys.exit(main())
