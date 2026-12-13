import json
import re

import gspread

from google.oauth2.service_account import Credentials

from services.integration_settings import get_setting


SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
]


def get_client():

    raw = get_setting("google_credentials")

    if not raw:
        raise RuntimeError(
            "لم يتم إعداد بيانات الربط مع Google"
        )

    info = json.loads(raw)

    credentials = Credentials.from_service_account_info(
        info,
        scopes=SCOPES
    )

    return gspread.authorize(credentials)


def get_spreadsheet():

    spreadsheet_id = get_setting(
        "spreadsheet_id"
    ).strip()

    match = re.search(
        r"/spreadsheets/d/([^/]+)",
        spreadsheet_id
    )

    if match:
        spreadsheet_id = match.group(1)

    if not spreadsheet_id:
        raise RuntimeError(
            "لم يتم تحديد ملف Google Sheets"
        )

    return get_client().open_by_key(
        spreadsheet_id
    )


def get_worksheet(title, headers):

    spreadsheet = get_spreadsheet()

    try:

        sheet = spreadsheet.worksheet(title)

    except gspread.WorksheetNotFound:

        sheet = spreadsheet.add_worksheet(
            title=title,
            rows=1000,
            cols=max(len(headers), 20)
        )

    if not sheet.row_values(1):

        sheet.append_row(
            headers,
            value_input_option="RAW"
        )

        sheet.freeze(rows=1)

    elif sheet.row_values(1) != headers:

        raise RuntimeError(
            "عناوين أعمدة المستودع لا تطابق النظام"
        )

    return sheet


def upsert_row(title, headers, values):

    sheet = get_worksheet(
        title,
        headers
    )

    identifier = str(values[0])

    existing = sheet.col_values(1)

    matches = [
        index
        for index, value in enumerate(existing, start=1)
        if index > 1 and value == identifier
    ]

    if len(matches) > 1:

        raise RuntimeError(
            "يوجد رقم مكرر في المستودع"
        )

    values = [
        "" if value is None else str(value)
        for value in values
    ]

    if matches:

        row_number = matches[0]

        end_column = gspread.utils.rowcol_to_a1(
            row_number,
            len(headers)
        )

        sheet.update(
            range_name=f"A{row_number}:{end_column}",
            values=[values],
            value_input_option="RAW"
        )

    else:

        sheet.append_row(
            values,
            value_input_option="RAW"
        )


def test_connection():

    spreadsheet = get_spreadsheet()

    return spreadsheet.title