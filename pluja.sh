
#!/bin/zsh
# Script to run extract.py for the current year and month, activating and deactivating the venv

# Activate virtual environment
source .venv/bin/activate

# Get current year and month
YEAR=$(date +%Y)
MONTH=$(date +%m)

# Run extract.py with year and month as arguments
python extract.py "$YEAR" "$MONTH"
python markdown.py "$YEAR" "$MONTH"

# Deactivate virtual environment
deactivate


cat quadern.md
