from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
import json
import os
from typing import Iterable

import requests

APPLE_TOP_GROSSING_URL = (
    "https://itunes.apple.com/us/rss/topgrossingapplications/"
    "limit=100/genre=6011/json"
)


@dataclass(frozen=True)
class RankedApp:
    rank: int
    app_id: str
    name: str


def fetch_google_play_photo_top_grossing() -> list[RankedApp]:
    """Fetch top 100 grossing apps from Google Play's photography category."""
    try:
        from google_play_scraper import collection, charts
    except ImportError as exc:
        raise RuntimeError(
            "google-play-scraper is required. Install it with `pip install google-play-scraper`."
        ) from exc

    items = charts(
        collection=collection.TOP_GROSSING,
        category="PHOTOGRAPHY",
        country="us",
        lang="en",
    )

    ranked: list[RankedApp] = []
    for idx, item in enumerate(items[:100], start=1):
        ranked.append(
            RankedApp(
                rank=idx,
                app_id=item["appId"],
                name=item["title"],
            )
        )
    return ranked


def fetch_app_store_photo_video_top_grossing() -> list[RankedApp]:
    """Fetch top 100 grossing apps from App Store photo & video category."""
    response = requests.get(APPLE_TOP_GROSSING_URL, timeout=30)
    response.raise_for_status()

    payload = response.json()
    entries = payload.get("feed", {}).get("entry", [])

    ranked: list[RankedApp] = []
    for idx, entry in enumerate(entries[:100], start=1):
        app_id = entry.get("id", {}).get("attributes", {}).get("im:id", "")
        name = entry.get("im:name", {}).get("label", "")
        ranked.append(RankedApp(rank=idx, app_id=app_id, name=name))

    return ranked


def parse_rows(rows: list[list[str]]) -> list[RankedApp]:
    apps: list[RankedApp] = []
    for row in rows:
        if len(row) < 3:
            continue
        try:
            rank = int(row[0])
        except (TypeError, ValueError):
            continue
        apps.append(RankedApp(rank=rank, app_id=row[1], name=row[2]))
    return apps


def calculate_trends(current: Iterable[RankedApp], previous: Iterable[RankedApp]) -> list[dict[str, str | int]]:
    """Sort apps by positive movement (rise) from previous day to current day."""
    previous_by_id = {app.app_id: app.rank for app in previous}

    trends: list[dict[str, str | int]] = []
    for app in current:
        old_rank = previous_by_id.get(app.app_id)
        if old_rank is None:
            change = 0
            prev_rank_output = "NEW"
        else:
            change = old_rank - app.rank
            prev_rank_output = old_rank

        trends.append(
            {
                "app_id": app.app_id,
                "name": app.name,
                "current_rank": app.rank,
                "previous_rank": prev_rank_output,
                "change": change,
            }
        )

    trends.sort(key=lambda item: (item["change"], -item["current_rank"]), reverse=True)
    return trends


def _worksheet_title(day: date) -> str:
    return day.isoformat()


def _previous_day_title(day: date) -> str:
    return day.fromordinal(day.toordinal() - 1).isoformat()


def _build_ranked_table(title: str, rows: list[RankedApp]) -> list[list[str | int]]:
    table: list[list[str | int]] = [[title], ["Rank", "App ID", "App Name"]]
    table.extend([[item.rank, item.app_id, item.name] for item in rows])
    return table


def _build_trends_table(title: str, rows: list[dict[str, str | int]]) -> list[list[str | int]]:
    table: list[list[str | int]] = [
        [title],
        ["Current Rank", "Previous Rank", "Change", "App ID", "App Name"],
    ]
    table.extend(
        [
            [
                item["current_rank"],
                item["previous_rank"],
                item["change"],
                item["app_id"],
                item["name"],
            ]
            for item in rows
        ]
    )
    return table


def _stack_tables(*tables: list[list[str | int]]) -> list[list[str | int]]:
    output: list[list[str | int]] = []
    for index, table in enumerate(tables):
        output.extend(table)
        if index != len(tables) - 1:
            output.extend([[], []])
    return output


def upload_daily_rankings_to_google_sheets(sheet_id: str, credentials_path: str | None = None) -> str:
    """Create today's worksheet and fill with 4 requested tables."""
    try:
        import gspread
    except ImportError as exc:
        raise RuntimeError("gspread is required. Install it with `pip install gspread`.") from exc

    if credentials_path:
        gc = gspread.service_account(filename=credentials_path)
    else:
        credentials_json = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON")
        if not credentials_json:
            raise RuntimeError(
                "Provide credentials path or GOOGLE_SERVICE_ACCOUNT_JSON env var."
            )
        gc = gspread.service_account_from_dict(json.loads(credentials_json))

    spreadsheet = gc.open_by_key(sheet_id)

    today = date.today()
    today_title = _worksheet_title(today)
    prev_title = _previous_day_title(today)

    gp_today = fetch_google_play_photo_top_grossing()
    ios_today = fetch_app_store_photo_video_top_grossing()

    gp_prev: list[RankedApp] = []
    ios_prev: list[RankedApp] = []

    try:
        previous_ws = spreadsheet.worksheet(prev_title)
        previous_values = previous_ws.get_all_values()

        gp_start = 2
        gp_end = gp_start + 100
        ios_start = gp_end + 4
        ios_end = ios_start + 100

        gp_prev = parse_rows(previous_values[gp_start:gp_end])
        ios_prev = parse_rows(previous_values[ios_start:ios_end])
    except Exception:
        # No previous worksheet/data: trends will show all apps with change=0.
        pass

    gp_trends = calculate_trends(gp_today, gp_prev)
    ios_trends = calculate_trends(ios_today, ios_prev)

    rows = _stack_tables(
        _build_ranked_table(
            "1) Google Play - Top 100 Grossing Apps (Photo category)", gp_today
        ),
        _build_ranked_table(
            "2) App Store - Top 100 Grossing Apps (Photo & Video category)", ios_today
        ),
        _build_trends_table(
            "3) Google Play trending (rank rise vs previous day)", gp_trends
        ),
        _build_trends_table(
            "4) App Store trending (rank rise vs previous day)", ios_trends
        ),
    )

    try:
        ws = spreadsheet.worksheet(today_title)
        ws.clear()
    except Exception:
        ws = spreadsheet.add_worksheet(title=today_title, rows=500, cols=8)

    ws.update("A1", rows)
    ws.freeze(rows=2)

    timestamp = datetime.utcnow().isoformat(timespec="seconds") + "Z"
    ws.update("H1", [["Last updated (UTC)", timestamp]])
    return today_title
