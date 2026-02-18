import os

from django.core.management.base import BaseCommand, CommandError

from jobs.store_rankings import upload_daily_rankings_to_google_sheets


class Command(BaseCommand):
    help = (
        "Fetch top grossing app rankings from Google Play + App Store and upload "
        "daily tables to Google Sheets."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--sheet-id",
            default=os.environ.get("GOOGLE_SHEETS_SPREADSHEET_ID"),
            help="Google Sheets spreadsheet ID (or set GOOGLE_SHEETS_SPREADSHEET_ID).",
        )
        parser.add_argument(
            "--credentials",
            default=os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"),
            help=(
                "Path to service-account credentials JSON "
                "(or set GOOGLE_APPLICATION_CREDENTIALS)."
            ),
        )

    def handle(self, *args, **options):
        sheet_id = options.get("sheet_id")
        credentials = options.get("credentials")

        if not sheet_id:
            raise CommandError("Missing --sheet-id / GOOGLE_SHEETS_SPREADSHEET_ID.")

        try:
            worksheet = upload_daily_rankings_to_google_sheets(
                sheet_id=sheet_id,
                credentials_path=credentials,
            )
        except Exception as exc:
            raise CommandError(str(exc)) from exc

        self.stdout.write(
            self.style.SUCCESS(
                f"Uploaded daily rankings to worksheet '{worksheet}' in spreadsheet {sheet_id}."
            )
        )
