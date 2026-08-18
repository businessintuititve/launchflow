#!/bin/bash
# Launch GPT-OSS Psychiatry chat in Terminal

PROJECT_DIR="$HOME/Desktop/gpt_oss_psychiatry"
DATA_DIR="$HOME/.local/share/gpt-oss-psychiatry"

# Build optional DB arguments only if the databases have been ingested.
DB_ARGS=()
if [ -f "$DATA_DIR/rxnorm.db" ]; then
    DB_ARGS+=(--rxnorm-db "$DATA_DIR/rxnorm.db")
fi
if [ -f "$DATA_DIR/dailymed_spl.db" ]; then
    DB_ARGS+=(--dailymed-db "$DATA_DIR/dailymed_spl.db")
fi
if [ -f "$DATA_DIR/loinc.db" ]; then
    DB_ARGS+=(--loinc-db "$DATA_DIR/loinc.db")
fi
if [ -f "$DATA_DIR/drugsatfda.db" ]; then
    DB_ARGS+=(--drugsatfda-db "$DATA_DIR/drugsatfda.db")
fi

# Make sure we're in the project directory and the virtual environment is active.
cd "$PROJECT_DIR" || exit 1
source .venv/bin/activate

# Run the CLI.
echo "Starting GPT-OSS Psychiatry chat..."
if [ ${#DB_ARGS[@]} -gt 0 ]; then
    echo "Loaded local databases: ${DB_ARGS[*]}"
else
    echo "No local databases found in $DATA_DIR. Run ingest scripts to enable source grounding."
fi
gpt-oss-psych "${DB_ARGS[@]}"

# Keep the Terminal window open if the CLI exits for any reason.
echo ""
read -n 1 -s -r -p "Press any key to close..."
