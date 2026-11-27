#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov 27 14:03:57 2026

@author: linuxlaptop
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Rewrites 'output' folder path references inside all .py scripts in python_scripts/:
  - .csv references -> /home/linuxlaptop/Documents/Python Experiments/NC Election Data/csv files
  - .png references -> /home/linuxlaptop/Documents/Python Experiments/NC Election Data/output_images
  - .parquet references remain in output/
"""

from pathlib import Path
import re
import shutil

BASE_DIR = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data")
SCRIPTS_DIR = BASE_DIR / "python_scripts"
BACKUP_DIR = SCRIPTS_DIR / "_backup_paths"
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

py_files = sorted(
    p for p in SCRIPTS_DIR.glob("*.py") if p.name != "update_script_paths.py"
)

updated_files = 0

for py_path in py_files:
    original = py_path.read_text(encoding="utf-8")
    modified = original

    # 1. Inject csv_dir and img_dir right below output_dir = Path(...) if needed
    has_csv = ".csv" in modified
    has_png = ".png" in modified

    if (has_csv or has_png) and "csv_dir =" not in modified:
        output_dir_re = re.compile(
            r'(output_dir\s*=\s*Path\(\s*["\'][^"\']+["\']\s*\))'
        )
        replacement = (
            r"\1\n"
            r'csv_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/csv files")\n'
            r'img_dir = Path("/home/linuxlaptop/Documents/Python Experiments/NC Election Data/output_images")'
        )
        modified = output_dir_re.sub(replacement, modified, count=1)

    # 2. Redirect output_dir / "*.csv" -> csv_dir / "*.csv"
    modified = re.sub(
        r'output_dir\s*/\s*(["\'][^"\']+\.csv["\'])',
        r"csv_dir / \1",
        modified,
    )

    # 3. Redirect output_dir / "*.png" -> img_dir / "*.png"
    modified = re.sub(
        r'output_dir\s*/\s*(["\'][^"\']+\.png["\'])',
        r"img_dir / \1",
        modified,
    )

    # 4. Also catch any direct string paths ending in /output/file.csv or /output/file.png
    modified = re.sub(
        r'(/NC Election Data)/output/([^"\']+\.csv)',
        r"\1/csv files/\2",
        modified,
    )
    modified = re.sub(
        r'(/NC Election Data)/output/([^"\']+\.png)',
        r"\1/output_images/\2",
        modified,
    )

    if modified != original:
        shutil.copy2(py_path, BACKUP_DIR / py_path.name)
        py_path.write_text(modified, encoding="utf-8")
        updated_files += 1
        print(f"[UPDATED]   {py_path.name}")
    else:
        print(f"[UNCHANGED] {py_path.name}")

print(f"\nFinished! Updated {updated_files} script(s).")
print(f"Original backups saved in: {BACKUP_DIR}")
