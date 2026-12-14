"""Rebuild the reading lists and data exports from the graph: python3 build.py"""
import subprocess, sys
sys.exit(subprocess.call([sys.executable, "tools/critical-research/scripts/lists.py", "graph", ".", "--annotations", "graph/annotations.json"]))
