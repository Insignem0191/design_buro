"""Launch the Blender Lab stdio client, using only this account's private socket."""
import os
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
os.environ["BLENDER_PATH"] = str(root / "Bureau/blender")
sys.path.insert(0, str(root / ".buro/client"))
from blmcp import main

sys.exit(main())
