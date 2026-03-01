# AI Powered Email Spam Detection (Gmail Integrated)

This project builds a lightweight AI spam detector and connects it directly to Gmail.

## What this does
- Trains a lightweight model (`TF-IDF + LogisticRegression`) using your own mailbox history
- Uses Gmail's existing labels as bootstrap training data:
  - `in:spam` -> spam
  - `in:inbox` (excluding social/promotions by default) -> ham
- Classifies recent inbox mail and can move AI-detected spam into Gmail Spam
- Supports running multiple Gmail accounts in one command
- Supports daily scheduled execution

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Gmail setup (one-time)

1. Open Google Cloud Console.
2. Create/select a project.
3. Enable `Gmail API`.
4. Configure OAuth consent screen.
5. Create OAuth Client ID: `Desktop app`.
6. Download JSON and place it in project root as `credentials.json`.

On first OAuth run, browser login opens and token JSON is created locally.

## Token files for each account

In `accounts.json`, the `token` value is not something you download manually. It is created by OAuth when you authenticate that account.

Generate one token per account:

```bash
python init_gmail_account.py --credentials credentials_personal.json --token token_personal.json
python init_gmail_account.py --credentials credentials_work.json --token token_work.json
```

When each command opens Google login, sign in with that specific mailbox.

## Train model directly from Gmail

```bash
python train_from_gmail.py \
  --credentials credentials.json \
  --token token.json \
  --spam-max 800 \
  --ham-max 800 \
  --model-out models/spam_model.joblib \
  --dataset-out data/gmail_training_data.csv
```

Notes:
- No manual dataset is needed.
- `data/gmail_training_data.csv` is generated automatically.

## Classify inbox mail (dry run)

```bash
python classify_gmail.py \
  --credentials credentials.json \
  --token token.json \
  --model models/spam_model.joblib \
  --query "in:inbox newer_than:7d" \
  --max-results 100 \
  --threshold 0.85
```

## Apply actions in Gmail (move to Spam)

```bash
python classify_gmail.py \
  --credentials credentials.json \
  --token token.json \
  --model models/spam_model.joblib \
  --threshold 0.85 \
  --apply \
  --label-name AI_SPAM
```

With `--apply`, predicted spam is moved to Gmail Spam (`SPAM` label + remove `INBOX`).

## Run multiple accounts at once

Create `accounts.json` from `accounts.example.json`:

```json
{
  "accounts": [
    {
      "name": "personal",
      "credentials": "credentials_personal.json",
      "token": "token_personal.json"
    },
    {
      "name": "work",
      "credentials": "credentials_work.json",
      "token": "token_work.json"
    }
  ]
}
```

Then run:

```bash
python classify_gmail.py \
  --accounts-config accounts.json \
  --model models/spam_model.joblib \
  --query "in:inbox newer_than:1d" \
  --threshold 0.85 \
  --apply
```

If `accounts.json` exists in project root, `python classify_gmail.py` now auto-uses it.

## Background scheduling (launchd on macOS)

The project includes:
- `scripts/run_spam_job.sh` (actual job command)
- `deploy/com.aakashr.mailspam.daily.plist` (launchd definition, 02:00 daily)
- `scripts/install_launchd.sh` (installer)

Install and enable:

```bash
./scripts/install_launchd.sh
```

Run once now (optional):

```bash
launchctl kickstart -k gui/$(id -u)/com.aakashr.mailspam.daily
```

View status/logs:

```bash
launchctl print gui/$(id -u)/com.aakashr.mailspam.daily
cat logs/launchd.out.log
cat logs/launchd.err.log
```

Disable/remove:

```bash
launchctl bootout gui/$(id -u)/com.aakashr.mailspam.daily
rm -f ~/Library/LaunchAgents/com.aakashr.mailspam.daily.plist
```

## Background scheduling (cron alternative)

Use line from `deploy/cron.example`:

```bash
crontab -e
```

Paste:

```cron
0 2 * * * cd /Users/aakashr/Downloads/Personal/mail-spam-removal && /bin/zsh /Users/aakashr/Downloads/Personal/mail-spam-removal/scripts/run_spam_job.sh >> /Users/aakashr/Downloads/Personal/mail-spam-removal/logs/cron.log 2>&1
```

## Optional local API

```bash
uvicorn app:app --reload
```

## Files
- `src/spam_detector.py`: ML pipeline
- `src/gmail_client.py`: Gmail OAuth + message parsing + label operations
- `train_from_gmail.py`: Gmail-to-training-data and model training
- `init_gmail_account.py`: OAuth token generation per Gmail account
- `classify_gmail.py`: Inbox classification and optional spam move
- `scripts/run_spam_job.sh`: command run by schedulers
- `deploy/com.aakashr.mailspam.daily.plist`: launchd job definition
- `deploy/cron.example`: cron entry example
- `app.py`: text prediction API
