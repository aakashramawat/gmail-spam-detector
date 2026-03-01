#!/bin/zsh
set -euo pipefail

PROJECT_DIR="/Users/aakashr/Downloads/Personal/mail-spam-removal"
cd "$PROJECT_DIR"

if [ -f ".venv/bin/activate" ]; then
  source ".venv/bin/activate"
fi

python classify_gmail.py \
  --accounts-config accounts.json \
  --model models/spam_model.joblib \
  --query "in:inbox newer_than:1d" \
  --threshold 0.85 \
  --apply
