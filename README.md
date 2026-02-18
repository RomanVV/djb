## Daily app store rankings uploader

This project now includes a Django management command that does exactly what you asked:

1. Gets **Top 100 Grossing** apps from **Google Play / Photo** category.
2. Gets **Top 100 Grossing** apps from **App Store / Photo & Video** category.
3. Builds a **Google Play trending** table sorted by position rise from the previous day.
4. Builds an **App Store trending** table sorted by position rise from the previous day.

It uploads all four tables into a **new Google Sheets worksheet per day** named `YYYY-MM-DD`.

## Setup

```bash
pip install -r requirements.txt
```

Create a Google Cloud service account, enable Google Sheets API, and share your target spreadsheet with the service account email.

Set environment variables:

```bash
export GOOGLE_SHEETS_SPREADSHEET_ID="<your_google_sheet_id>"
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/service_account.json"
```

## Run

```bash
python manage.py update_store_rankings
```

Optional explicit flags:

```bash
python manage.py update_store_rankings \
  --sheet-id "<spreadsheet_id>" \
  --credentials "/path/to/service_account.json"
```

## Scheduling (daily)

Use cron to run once per day, e.g. at 06:00 UTC:

```cron
0 6 * * * cd /workspace/djb && /usr/bin/python3 manage.py update_store_rankings >> /var/log/store_rankings.log 2>&1
```
