"""Blender CLI for one project and one shot per process."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from engine.runner import main

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not args:
        raise SystemExit("Expected -- <project directory> <shot label> [options]")
    main(Path(args[0]) / "blender", args[1:])
