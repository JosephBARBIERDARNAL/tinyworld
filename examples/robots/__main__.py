"""Preview and export one of the original Afterward robots."""

import argparse
import importlib
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("robot", choices=("cutter", "riveter", "hauler", "welder"))
    parser.add_argument("clip", nargs="?", default="idle")
    parser.add_argument("--output", type=Path, default=Path("previews/robot"))
    parser.add_argument("--no-open", action="store_true")
    parser.add_argument(
        "--all-clips",
        action="store_true",
        help="Export all clips with the original game crops",
    )
    args = parser.parse_args()
    recipe = importlib.import_module(f"examples.robots.{args.robot}")
    if args.clip not in recipe.CLIPS:
        parser.error(f"Available clips: {', '.join(recipe.CLIPS)}")
    args.output.mkdir(parents=True, exist_ok=True)
    animation = recipe.animation(args.clip)
    if args.all_clips:
        from .export import export_sheets

        export_sheets(recipe, args.output)
    else:
        animation.save_sheet(
            args.output / "sheet.png",
            emissive_path=args.output / "emissive.png",
            metadata_path=args.output / "sheet.json",
        )
    animation.save_gif(args.output / "animation.gif")
    print(
        animation.preview(args.output / "preview.html", open_browser=not args.no_open)
    )


if __name__ == "__main__":
    main()
