#!/usr/bin/env bash
set -euo pipefail

# 1. Navigate to your project folder
PROJECT_DIR="/home/linuxlaptop/Documents/Python Experiments/NC Election Data"
REPO_NAME="nc-voter-registration-analysis"
VISIBILITY="--public"   # Change to "--private" if you prefer a private repo

cd "$PROJECT_DIR"

# 2. Create a .gitignore file to exclude the 4GB raw data and temporary files
cat << 'EOF' > .gitignore
# Exclude raw 4GB voter file and extracted shapefiles
data/
*.txt
*.zip
*.shp
*.shx
*.dbf
*.prj
*.cpg
output/nc_shapefile_extracted/

# Exclude Python and Spyder cache/temp files
__pycache__/
*.py[cod]
.spyderproject/
.spyproject/
.ipynb_checkpoints/
EOF

# 3. Initialize Git repo (if not already initialized) and make initial commit
if [ ! -d ".git" ]; then
    git init -b main
fi

git add .
git commit -m "Initial commit: NC voter registration scripts, maps, and demographic charts" || echo "Nothing new to commit."

# 4. Create the new GitHub repository and push everything up
gh repo create "$REPO_NAME" $VISIBILITY --source=. --remote=origin --push

echo "Done! Your project is now live on GitHub under repository: $REPO_NAME"

