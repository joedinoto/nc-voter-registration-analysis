#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Nov 26 13:03:19 2026

@author: linuxlaptop
"""

from pathlib import Path
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import polars as pl

# Check if any county boundary files already exist locally on your Linux Mint machine
search_roots = [Path("/usr"), Path("/home/linuxlaptop")]
found_files = []
for root in search_roots:
  if root.exists():
    for ext in ("*count*.geojson", "*count*.shp", "*count*.json"):
      found_files.extend(list(root.rglob(ext))[:5])

print("Local county boundary files found:", found_files)
