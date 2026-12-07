"""Slightly warmer light and restrained highlights; preserves concrete material graphs."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cool_concrete
import importlib
importlib.reload(cool_concrete)
cool_concrete.apply(lighting_only=True)
