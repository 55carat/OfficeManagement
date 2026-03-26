"""
Encrypted local persistence layer.
All data written to an obscure hidden folder using opaque filenames.
"""
import os
import json
import hashlib
from base64 import urlsafe_b64encode
from datetime import datetime, date, timedelta

from cryptography.fernet import Fernet

# ── Internals ─────────────────────────────────────────────────────────────────
_APP_KEY  = b"_ofc_mgmt_intrnl_42xq_2024_key!!"  # 32 bytes
BASE_DIR  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Obscure folder name — not obviously a data store
_ROOT = os.path.join(BASE_DIR, "._xd")
os.makedirs(_ROOT, exist_ok=True)

# Make the folder hidden on Windows
try:
    import ctypes
    ctypes.windll.kernel32.SetFileAttributesW(_ROOT, 0x02)
except Exception:
    pass

# Opaque filenames
_F_SESSION      = os.path.join(_ROOT, "ix.bin")   # global session
_F_ADMIN_USERS  = os.path.join(_ROOT, "au.bin")   # admin employee cache
_F_PAYROLL  = "p0.bin"                              # per-user
_F_LEAVE    = "l0.bin"                              # per-user
_F_STATE    = "t0.bin"                              # per-user (lunch / daily state)


def _fernet() -> Fernet:
    return Fernet(urlsafe_b64encode(hashlib.sha256(_APP_KEY).digest()))


def _enc(data: dict) -> bytes:
    return _fernet().encrypt(json.dumps(data, default=str).encode())


def _dec(raw: bytes) -> dict:
    return json.loads(_fernet().decrypt(raw).decode())


def _uid_dir(email: str) -> str:
    """Return a per-user opaque directory path, creating it if needed."""
    uid  = hashlib.sha256(email.strip().lower().encode()).hexdigest()[:24]
    path = os.path.join(_ROOT, uid)
    os.makedirs(path, exist_ok=True)
    return path


def _save(path: str, data: dict) -> None:
    with open(path, "wb") as f:
        f.write(_enc(data))


def _load(path: str) -> dict:
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "rb") as f:
            return _dec(f.read())
    except Exception:
        return {}


# ── Session ───────────────────────────────────────────────────────────────────

def save_session(email: str, profile_stage: int, user_data: dict) -> None:
    _save(_F_SESSION, {
        "e":  email,
        "ps": profile_stage,
        "ts": datetime.now().isoformat(),
        "ud": user_data,
    })


def load_session() -> dict | None:
    raw = _load(_F_SESSION)
    if not raw:
        return None
    # Normalize keys for backward compat
    return {
        "email":         raw.get("e",  raw.get("email",  "")),
        "profile_stage": raw.get("ps", raw.get("profile_stage", 1)),
        "timestamp":     raw.get("ts", raw.get("timestamp", "")),
        "user_data":     raw.get("ud", raw.get("user_data", {})),
    }


def clear_session() -> None:
    if os.path.exists(_F_SESSION):
        os.remove(_F_SESSION)


def is_session_valid(max_hours: float = 8.0) -> bool:
    s = load_session()
    if not s:
        return False
    try:
        saved = datetime.fromisoformat(s["timestamp"])
        return (datetime.now() - saved).total_seconds() / 3600 < max_hours
    except Exception:
        return False


# ── Admin cache ───────────────────────────────────────────────────────────────

def load_admin_users() -> list:
    """Load cached employee list (empty list if not cached yet)."""
    d = _load(_F_ADMIN_USERS)
    return d.get("u", [])


def save_admin_users(users: list) -> None:
    """Persist employee list to encrypted local cache."""
    _save(_F_ADMIN_USERS, {"u": users, "ts": datetime.now().isoformat()})


def clear_admin_users() -> None:
    if os.path.exists(_F_ADMIN_USERS):
        os.remove(_F_ADMIN_USERS)


# ── Payroll ───────────────────────────────────────────────────────────────────

def _payroll_path(email: str) -> str:
    return os.path.join(_uid_dir(email), _F_PAYROLL)


def load_payroll(email: str) -> dict:
    return _load(_payroll_path(email))


def save_payroll(email: str, data: dict) -> None:
    _save(_payroll_path(email), data)


def record_in_time(email: str) -> None:
    """Record morning in-time for today only if not already recorded."""
    data  = load_payroll(email)
    today = date.today().isoformat()
    data.setdefault(today, {})
    if "in_time" not in data[today]:
        data[today]["in_time"] = datetime.now().strftime("%H:%M")
    save_payroll(email, data)


def record_lunch_out(email: str) -> None:
    data  = load_payroll(email)
    today = date.today().isoformat()
    data.setdefault(today, {})["lunch_out"] = datetime.now().strftime("%H:%M")
    save_payroll(email, data)


def record_lunch_in(email: str) -> None:
    data  = load_payroll(email)
    today = date.today().isoformat()
    data.setdefault(today, {})["lunch_in"] = datetime.now().strftime("%H:%M")
    save_payroll(email, data)


def record_out_time(email: str) -> None:
    data  = load_payroll(email)
    today = date.today().isoformat()
    data.setdefault(today, {})["out_time"] = datetime.now().strftime("%H:%M")
    save_payroll(email, data)


def get_today_punch(email: str) -> dict:
    return load_payroll(email).get(date.today().isoformat(), {})


# ── Leave / Attendance ────────────────────────────────────────────────────────

def _leave_path(email: str) -> str:
    return os.path.join(_uid_dir(email), _F_LEAVE)


def load_leave(email: str) -> dict:
    return _load(_leave_path(email))


def save_leave(email: str, data: dict) -> None:
    _save(_leave_path(email), data)


def mark_attendance(email: str, joining_date_str: str = "") -> None:
    """
    Mark today as Present (even on Sunday if the user logs in).
    Fill gaps since the last recorded date as Leave or Sunday.
    """
    data      = load_leave(email)
    today     = date.today()
    today_str = today.isoformat()

    # Determine gap-fill start point
    if data:
        last_str  = max(data.keys())
        fill_from = date.fromisoformat(last_str) + timedelta(days=1)
    elif joining_date_str:
        try:
            fill_from = date.fromisoformat(joining_date_str)
        except ValueError:
            fill_from = today
    else:
        fill_from = today

    # Fill gaps (never overwrite existing entries)
    cur = fill_from
    while cur < today:
        ds = cur.isoformat()
        if ds not in data:
            data[ds] = "Sunday" if cur.weekday() == 6 else "Leave"
        cur += timedelta(days=1)

    # Today: always Present when this function is called (user is logging in)
    data[today_str] = "Present"

    save_leave(email, data)


# ── Lunch state ───────────────────────────────────────────────────────────────

def _state_path(email: str) -> str:
    return os.path.join(_uid_dir(email), _F_STATE)


def get_lunch_state(email: str) -> str:
    """Returns 'working' or 'at_lunch'. Resets to 'working' each new day."""
    d     = _load(_state_path(email))
    today = date.today().isoformat()
    if d.get("ld") == today:          # ld = lunch_date (opaque key)
        return d.get("ls", "working") # ls = lunch_state
    return "working"


def set_lunch_state(email: str, state: str) -> None:
    d = _load(_state_path(email))
    d["ls"] = state
    d["ld"] = date.today().isoformat()
    _save(_state_path(email), d)
