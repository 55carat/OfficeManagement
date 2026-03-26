import os
import threading
from datetime import datetime

import gspread
from google.oauth2.service_account import Credentials

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CREDENTIALS_FILE = os.path.join(BASE_DIR, "credentials.json")

# ─── CONFIG ───────────────────────────────────────────────────────────────
SHEET_ID = "1FLnsxO-MrpHHqc3C9H3h_Xmw_twJKFWr43tERVntSos"   # ✅ NEW (IMPORTANT)
USERS_SHEET = "configuration"           # your tab name
# ──────────────────────────────────────────────────────────────────────────

SCOPES = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

# Column names must match your spreadsheet headers exactly (row 1)
HEADERS = [
    "FIRST NAME", "LAST NAME", "EMAIL", "PASSWORD", "AADHAR NUMBER",
    "ADDRESS", "BANK NAME", "IFSC CODE", "ACC NUMBER", "Policy Accepted",
    "PRIMARY NO.", "LAST LOGIN", "GUARDIAN NUMBER", "JOINING DATE",
    "ACTIVE", "ROLE", "PROFILE_STAGE",
]

# 1-based column index for each header
COL = {header: i + 1 for i, header in enumerate(HEADERS)}

_lock = threading.Lock()


def _get_sheet() -> gspread.Worksheet:
    creds = Credentials.from_service_account_file(CREDENTIALS_FILE, scopes=SCOPES)
    client = gspread.authorize(creds)

    # ✅ CHANGED HERE (NAME → SHEET ID)
    return client.open_by_key(SHEET_ID).worksheet(USERS_SHEET)


# ── Read ──────────────────────────────────────────────────────────────────────

def find_user(email: str) -> tuple[int | None, dict | None]:
    """Return (row_index, user_dict) or (None, None). row_index is 1-based."""
    with _lock:
        sheet = _get_sheet()
        records = sheet.get_all_records()
        for i, row in enumerate(records, start=2):   # row 1 = header
            if str(row.get("EMAIL", "")).strip().lower() == email.strip().lower():
                return i, row
    return None, None


# ── Create ────────────────────────────────────────────────────────────────────

def create_user(name: str, email: str, password: str) -> bool:
    """Append a new user row with PROFILE_STAGE = 1. Returns True on success."""
    parts = name.strip().split(" ", 1)
    first = parts[0]
    last  = parts[1] if len(parts) > 1 else ""

    row = [""] * len(HEADERS)
    row[COL["FIRST NAME"]   - 1] = first
    row[COL["LAST NAME"]    - 1] = last
    row[COL["EMAIL"]        - 1] = email.strip()
    row[COL["PASSWORD"]     - 1] = password
    row[COL["JOINING DATE"] - 1] = datetime.now().strftime("%Y-%m-%d")
    row[COL["ACTIVE"]       - 1] = "TRUE"
    row[COL["ROLE"]         - 1] = "Data Entry"
    row[COL["PROFILE_STAGE"]- 1] = 1

    with _lock:
        sheet = _get_sheet()
        sheet.append_row(row, value_input_option="USER_ENTERED")
    return True


# ── Update helpers ────────────────────────────────────────────────────────────

def _set_cell(row_idx: int, col_name: str, value) -> None:
    """Internal: update a single cell (assumes caller holds _lock or sheet ref)."""
    sheet = _get_sheet()
    sheet.update_cell(row_idx, COL[col_name], value)


def update_details(email: str, data: dict) -> bool:
    """Save personal details and advance PROFILE_STAGE to 2."""
    row_idx, _ = find_user(email)
    if not row_idx:
        return False

    field_map = {
        "FIRST NAME":      data.get("first_name", ""),
        "LAST NAME":       data.get("last_name",  ""),
        "AADHAR NUMBER":   data.get("aadhar",     ""),
        "ADDRESS":         data.get("address",    ""),
        "BANK NAME":       data.get("bank_name",  ""),
        "IFSC CODE":       data.get("ifsc",       ""),
        "ACC NUMBER":      data.get("acc_number", ""),
        "PRIMARY NO.":     data.get("primary_no", ""),
        "GUARDIAN NUMBER": data.get("guardian_no",""),
        "PROFILE_STAGE":   2,
    }

    with _lock:
        sheet = _get_sheet()
        for col_name, value in field_map.items():
            sheet.update_cell(row_idx, COL[col_name], value)
    return True


def set_stage(email: str, stage: int) -> bool:
    """Advance PROFILE_STAGE to `stage` for the given user."""
    row_idx, _ = find_user(email)
    if not row_idx:
        return False
    with _lock:
        _get_sheet().update_cell(row_idx, COL["PROFILE_STAGE"], stage)
    return True


def accept_policy(email: str) -> bool:
    """Mark policy as accepted and set PROFILE_STAGE = 4."""
    row_idx, _ = find_user(email)
    if not row_idx:
        return False
    with _lock:
        sheet = _get_sheet()
        sheet.update_cell(row_idx, COL["Policy Accepted"], "TRUE")
        sheet.update_cell(row_idx, COL["PROFILE_STAGE"],   4)
    return True


def update_last_login(email: str) -> None:
    """Stamp the current date-time in LAST LOGIN column."""
    row_idx, _ = find_user(email)
    if row_idx:
        with _lock:
            _get_sheet().update_cell(
                row_idx,
                COL["LAST LOGIN"],
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            )


# ── Admin functions ───────────────────────────────────────────────────────────

# Configure this to point to your admin Google Sheet
ADMIN_SHEET_ID   = ""          # Paste admin sheet ID here
ADMIN_DATA_SHEET = "adminData"  # Tab name inside that sheet


def _get_admin_sheet() -> gspread.Worksheet:
    if not ADMIN_SHEET_ID:
        raise ValueError(
            "ADMIN_SHEET_ID is not configured in services/sheets.py"
        )
    creds  = Credentials.from_service_account_file(CREDENTIALS_FILE, scopes=SCOPES)
    client = gspread.authorize(creds)
    return client.open_by_key(ADMIN_SHEET_ID).worksheet(ADMIN_DATA_SHEET)


def get_all_users() -> list[dict]:
    """Return all rows from the employees sheet."""
    with _lock:
        return _get_sheet().get_all_records()


def admin_delete_user(email: str) -> bool:
    """Delete a user row from the sheet."""
    row_idx, _ = find_user(email)
    if not row_idx:
        return False
    with _lock:
        _get_sheet().delete_rows(row_idx)
    return True


def admin_update_password(email: str, new_password: str) -> bool:
    row_idx, _ = find_user(email)
    if not row_idx:
        return False
    with _lock:
        _get_sheet().update_cell(row_idx, COL["PASSWORD"], new_password)
    return True


def admin_update_role(email: str, role: str) -> bool:
    row_idx, _ = find_user(email)
    if not row_idx:
        return False
    with _lock:
        _get_sheet().update_cell(row_idx, COL["ROLE"], role)
    return True


def admin_write_record(data: dict) -> bool:
    """Append a record to the admin data sheet."""
    try:
        sheet = _get_admin_sheet()
        headers = sheet.row_values(1)
        if not headers:
            return False
        row = [str(data.get(h, "")) for h in headers]
        with _lock:
            sheet.append_row(row, value_input_option="USER_ENTERED")
        return True
    except Exception:
        return False