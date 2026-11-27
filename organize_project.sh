#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="/home/linuxlaptop/Documents/Python Experiments/NC Election Data"
cd "$PROJECT_DIR"

# 1. Create target subdirectories if they don't exist
mkdir -p "python_scripts"
mkdir -p "output_images"
mkdir -p "csv files"

# Helper function: uses 'git mv' if file is tracked by Git, otherwise regular 'mv'
smart_move() {
    local src="$1"
    local dest_dir="$2"
    local base
    base=$(basename "$src")

    # Skip if source doesn't exist or is already in the destination folder
    [ -e "$src" ] || return 0
    [ "$(dirname "$src")" = "./$dest_dir" ] && return 0

    if git ls-files --error-unmatch "$src" >/dev/null 2>&1; then
        git mv -f "$src" "$dest_dir/$base"
    else
        mv -f "$src" "$dest_dir/$base"
    fi
    echo "Moved: $src -> $dest_dir/$base"
}

# 2. Move all .py files (from top level and output/) into python_scripts/
while IFS= read -r -d '' file; do
    smart_move "$file" "python_scripts"
done < <(find . -maxdepth 2 -type f -name "*.py" -not -path "./python_scripts/*" -print0)

# 3. Move all .png files (from top level and output/) into output_images/
while IFS= read -r -d '' file; do
    smart_move "$file" "output_images"
done < <(find . -maxdepth 2 -type f -name "*.png" -not -path "./output_images/*" -print0)

# 4. Move all .csv and .ods files (from top level and output/) into "csv files"/
while IFS= read -r -d '' file; do
    smart_move "$file" "csv files"
done < <(find . -maxdepth 2 -type f \( -name "*.csv" -o -name "*.ods" \) -not -path "./csv files/*" -print0)

# 5. Ensure any .md files sit at the top level of NC Election Data/
while IFS= read -r -d '' file; do
    base=$(basename "$file")
    if [ ! -e "./$base" ]; then
        if git ls-files --error-unmatch "$file" >/dev/null 2>&1; then
            git mv "$file" "./$base"
        else
            mv "$file" "./$base"
        fi
        echo "Moved to root: $file -> ./$base"
    fi
done < <(find . -mindepth 2 -maxdepth 2 -type f -name "*.md" -print0)

# 6. Update .gitignore entries for any large CSVs now inside "csv files"/
if [ -f ".gitignore" ]; then
    sed -i 's|^filtered_results.csv$|csv files/filtered_results.csv|g' .gitignore
    sed -i 's|^output/repeated_all_fields.csv$|csv files/repeated_all_fields.csv|g' .gitignore
fi

echo ""
echo "Cleanup complete! Current top-level layout:"
ls -la

