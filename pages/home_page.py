"""Dashboard home page — sidebar + reactive content area."""
from __future__ import annotations
import asyncio
from datetime import datetime, date, timedelta
import calendar as cal_lib

from nicegui import app, ui
from services import local_storage, sheets
from utils.styles import DARK_CSS, SIDEBAR_CSS

TARGET_MIN = 485

NAV_ITEMS = [
    {"key": "workplace",     "icon": "work_outline",    "label": "Workplace"},
    {"key": "profile",       "icon": "person_outline",  "label": "My Profile"},
    {"key": "attendance",    "icon": "calendar_today",  "label": "Attendance"},
    {"key": "payroll",       "icon": "payments",        "label": "Payroll"},
    {"key": "leave",         "icon": "event_available", "label": "Leave"},
    None,
    {"key": "announcements", "icon": "campaign",        "label": "Announcements"},
    {"key": "settings",      "icon": "settings",        "label": "Settings"},
]


# ── Shared helpers ────────────────────────────────────────────────────────────

def _calc_minutes(in_t: str, l_out: str, l_in: str, out_t: str) -> int | None:
    fmt = "%H:%M"
    try:
        t_in  = datetime.strptime(in_t,  fmt)
        t_out = datetime.strptime(out_t, fmt)
        total_secs = (t_out - t_in).total_seconds()
        if total_secs <= 0:
            return 0
        total = int(total_secs / 60)
        if l_out not in ("—", "", None) and l_in not in ("—", "", None):
            lunch_secs = (
                datetime.strptime(l_in, fmt) - datetime.strptime(l_out, fmt)
            ).total_seconds()
            if lunch_secs > 0:
                total -= int(lunch_secs / 60)
        return max(total, 0)
    except Exception:
        return None


def _card(extra: str = "") -> ui.element:
    return ui.element("div").style(
        f"background:#0f0f0f; border:1px solid #1e1e1e; border-radius:16px; "
        f"padding:26px 28px; {extra}"
    )


def _section_title(text: str) -> None:
    ui.label(text).style(
        "font-size:11px; font-weight:700; letter-spacing:1.5px; "
        "color:#555; text-transform:uppercase; margin-bottom:14px; display:block;"
    )


def _profile_row(label: str, value: str) -> None:
    with ui.row().style("padding:11px 0; border-bottom:1px solid #1a1a1a; align-items:center;"):
        ui.label(label).style("color:#666; font-size:13px; width:180px; flex-shrink:0;")
        ui.label(value or "—").style("color:#fff; font-size:14px;")


def _coming_soon(section: str) -> None:
    with ui.column().style(
        "align-items:center; justify-content:center; gap:16px; padding:100px 0;"
    ):
        ui.icon("construction").style("font-size:64px; color:#2a2a2a;")
        ui.label(section).style("font-size:22px; font-weight:700; color:#333;")
        ui.label("This section is coming soon").style("font-size:14px; color:#444;")


# ── Content: Workplace ────────────────────────────────────────────────────────

def _build_workplace(user: dict) -> None:
    first = user.get("FIRST NAME", "User")
    role  = user.get("ROLE", "Employee")
    with ui.element("div").style(
        "background:linear-gradient(135deg,#1e3a5f,#0f1f3d); "
        "border:1px solid #1e3a5f; border-radius:16px; padding:30px 32px; "
        "display:flex; align-items:center; justify-content:space-between;"
    ):
        with ui.column().style("gap:6px;"):
            ui.label(f"Welcome back, {first}!").style(
                "font-size:24px; font-weight:700; color:#fff;"
            )
            ui.label(f"{role}  ·  {datetime.now().strftime('%A, %d %B %Y')}").style(
                "font-size:14px; color:#7aabf0;"
            )
        ui.icon("waving_hand").style("font-size:48px; color:#fbbf24;")


# ── Content: My Profile ───────────────────────────────────────────────────────

def _build_profile(user: dict, email: str) -> None:
    """Render profile. Shows session data immediately, then refreshes live from Sheets."""
    _refs: dict = {"container": None}

    def _render(u: dict) -> None:
        con = _refs["container"]
        con.clear()
        first = u.get("FIRST NAME", "")
        last  = u.get("LAST NAME",  "")
        name  = f"{first} {last}".strip() or "User"

        with con:
            with ui.element("div").style(
                "display:flex; align-items:center; gap:20px; "
                "background:#0f0f0f; border:1px solid #1e1e1e; border-radius:16px; "
                "padding:24px 28px; margin-bottom:20px;"
            ):
                with ui.element("div").style(
                    "width:72px; height:72px; border-radius:50%; background:#1e3a5f; "
                    "display:flex; align-items:center; justify-content:center; flex-shrink:0;"
                ):
                    ui.icon("person").style("font-size:40px; color:#60a5fa;")
                with ui.column().style("gap:4px;"):
                    ui.label(name).style("font-size:22px; font-weight:700; color:#fff;")
                    ui.label(u.get("ROLE", "Employee")).style("font-size:14px; color:#666;")
                    sc = "#22c55e" if u.get("ACTIVE") == "TRUE" else "#ef4444"
                    st = "Active"  if u.get("ACTIVE") == "TRUE" else "Inactive"
                    with ui.element("div").style(
                        f"display:inline-flex;align-items:center;gap:6px;"
                        f"background:{sc}22;border-radius:20px;padding:3px 10px;"
                    ):
                        ui.element("div").style(
                            f"width:6px;height:6px;border-radius:50%;background:{sc};"
                        )
                        ui.label(st).style(f"color:{sc};font-size:12px;font-weight:600;")

            with _card("margin-bottom:18px;"):
                _section_title("Personal Information")
                _profile_row("Full Name",       name)
                _profile_row("Email",           u.get("EMAIL", ""))
                _profile_row("Primary Mobile",  u.get("PRIMARY NO.", ""))
                _profile_row("Guardian Number", u.get("GUARDIAN NUMBER", ""))
                _profile_row("Aadhar Number",   u.get("AADHAR NUMBER", ""))
                _profile_row("Address",         u.get("ADDRESS", ""))

            with _card("margin-bottom:18px;"):
                _section_title("Bank Details")
                _profile_row("Bank Name",      u.get("BANK NAME", ""))
                _profile_row("IFSC Code",      u.get("IFSC CODE", ""))
                _profile_row("Account Number", u.get("ACC NUMBER", ""))

            with _card():
                _section_title("Employment Details")
                _profile_row("Role",          u.get("ROLE", ""))
                _profile_row("Joining Date",  u.get("JOINING DATE", ""))
                _profile_row("Status",        "Active" if u.get("ACTIVE") == "TRUE" else "Inactive")
                _profile_row("Policy Status", "Accepted" if u.get("Policy Accepted") == "TRUE" else "Pending")

    # Render session data immediately (no flicker)
    _refs["container"] = ui.element("div").style("width:100%;")
    _render(user)

    # Async live refresh from Sheets
    async def _live_refresh():
        try:
            loop = asyncio.get_event_loop()
            _, fresh = await loop.run_in_executor(None, sheets.find_user, email)
            if fresh:
                _render(fresh)
        except Exception:
            pass

    ui.timer(0.3, _live_refresh, once=True)


# ── Payroll: compact card (5-per-row grid) ────────────────────────────────────

def _payroll_card(date_str: str, punch: dict) -> None:
    d        = date.fromisoformat(date_str)
    today    = date.today()
    is_today = (d == today)
    is_sun   = (d.weekday() == 6)

    bg     = "#0a1628" if is_today else "#0a0a0a"
    border = "#1e3a5f" if is_today else "#1a1a1a"

    with ui.element("div").style(
        f"background:{bg}; border:1px solid {border}; border-radius:10px; padding:12px 14px;"
    ):
        # Date header
        with ui.row().style("align-items:center; justify-content:space-between; margin-bottom:6px;"):
            with ui.column().style("gap:0px;"):
                ui.label(d.strftime("%d %b")).style(
                    "color:#fff; font-size:13px; font-weight:700; line-height:1.2;"
                )
                ui.label(d.strftime("%A")).style("color:#555; font-size:10px;")
            if is_today:
                ui.element("div").style(
                    "width:6px;height:6px;border-radius:50%;background:#3b82f6;flex-shrink:0;"
                )

        if is_sun and not punch:
            ui.label("Sunday").style("color:#f59e0b; font-size:11px;")
            return

        if not punch:
            ui.label("No data").style("color:#333; font-size:11px;")
            return

        in_t  = punch.get("in_time",   "—")
        l_out = punch.get("lunch_out", "—")
        l_in  = punch.get("lunch_in",  "—")
        out_t = punch.get("out_time",  "—")

        if is_today:
            # Full punch breakdown for today
            for lbl, val in [("In", in_t), ("L.Out", l_out), ("L.In", l_in), ("Out", out_t)]:
                with ui.row().style("justify-content:space-between; margin-bottom:2px;"):
                    ui.label(lbl).style("color:#555; font-size:10px;")
                    ui.label(val or "—").style("color:#ccc; font-size:11px; font-weight:500;")
            # Live calculation
            now_str  = datetime.now().strftime("%H:%M")
            calc_out = out_t if out_t != "—" else now_str
            if in_t != "—":
                mins = _calc_minutes(in_t, l_out, l_in, calc_out)
                if mins is not None:
                    deficit = mins - TARGET_MIN
                    dc = "#22c55e" if deficit >= 0 else "#ef4444"
                    dl = (
                        f"+{deficit}m OT" if deficit > 0 else
                        f"{abs(deficit)}m short" if deficit < 0 else
                        "On target"
                    )
                    ui.label(f"{mins}m · {dl}").style(
                        f"color:{dc}; font-size:10px; font-weight:700; margin-top:4px;"
                    )
        else:
            # Past day — total only
            if in_t != "—":
                calc_out = out_t if out_t != "—" else in_t
                mins     = _calc_minutes(in_t, l_out, l_in, calc_out)
                if mins is not None:
                    deficit = mins - TARGET_MIN
                    dc = "#22c55e" if deficit >= 0 else "#ef4444"
                    dl = (f"+{deficit}m" if deficit > 0 else
                          f"-{abs(deficit)}m" if deficit < 0 else "✓")
                    ui.label(f"{mins} min").style("color:#aaa; font-size:12px; font-weight:600;")
                    ui.label(dl).style(f"color:{dc}; font-size:10px; font-weight:700;")
                else:
                    ui.label(f"In: {in_t}").style("color:#666; font-size:11px;")
            else:
                ui.label("Absent").style("color:#ef444466; font-size:11px;")


def _payroll_month(year: int, month: int, payroll: dict,
                   joining_date_str: str, expanded: bool) -> None:
    today    = date.today()
    _, n_days = cal_lib.monthrange(year, month)

    start = date(year, month, 1)
    if joining_date_str:
        try:
            jd = date.fromisoformat(joining_date_str)
            if jd.year == year and jd.month == month:
                start = jd
        except ValueError:
            pass
    end = min(date(year, month, n_days), today)

    # Dates newest-first
    dates = []
    cur   = end
    while cur >= start:
        dates.append(cur.isoformat())
        cur -= timedelta(days=1)

    label = date(year, month, 1).strftime("%B %Y")
    count = sum(1 for ds in dates if payroll.get(ds))

    with ui.expansion(
        f"📅  {label}  ({count} day{'s' if count != 1 else ''} recorded)",
        value=expanded,
    ).props("dark").style(
        "background:#0f0f0f; border:1px solid #1e1e1e; border-radius:14px; "
        "margin-bottom:16px; overflow:hidden; color:#fff;"
    ):
        if not dates:
            ui.label("No data for this month").style(
                "color:#444; font-size:13px; padding:16px;"
            )
            return

        # 5 cards per row, full width
        with ui.element("div").style(
            "display:grid; grid-template-columns:repeat(5,1fr); gap:8px; "
            "padding:8px 4px; width:100%; box-sizing:border-box;"
        ):
            for ds in dates:
                _payroll_card(ds, payroll.get(ds, {}))


def _build_payroll(user: dict, email: str) -> None:
    payroll      = local_storage.load_payroll(email)
    joining_date = str(user.get("JOINING DATE", ""))
    today        = date.today()
    cy, cm       = today.year, today.month
    py, pm       = (cy, cm - 1) if cm > 1 else (cy - 1, 12)

    # Salary card
    with _card("margin-bottom:24px;"):
        _section_title("Monthly Salary Estimate")
        with ui.row().style("align-items:flex-end; gap:12px; flex-wrap:wrap;"):
            ui.number(label="Enter Monthly Salary (₹)", min=0, step=100).props(
                "outlined dark"
            ).style("width:220px;")
            (
                ui.button("Calculate")
                .props("unelevated disable")
                .style(
                    "height:44px; border-radius:10px; background:#3b82f6; "
                    "color:#fff; opacity:0.4; cursor:not-allowed;"
                )
            )
        ui.label("Detailed salary calculation coming soon").style(
            "color:#444; font-size:12px; margin-top:8px;"
        )

    _payroll_month(cy, cm, payroll, joining_date, expanded=True)
    _payroll_month(py, pm, payroll, joining_date, expanded=False)


# ── Leave: calendar grid with colored day cards ────────────────────────────────

def _leave_month(year: int, month: int, leave: dict,
                 joining_date_str: str, expanded: bool) -> None:
    today    = date.today()
    _, n_days = cal_lib.monthrange(year, month)

    first_day     = date(year, month, 1)
    first_weekday = first_day.weekday()  # 0=Mon … 6=Sun

    start = first_day
    if joining_date_str:
        try:
            jd = date.fromisoformat(joining_date_str)
            if jd.year == year and jd.month == month:
                start = jd
        except ValueError:
            pass
    end = min(date(year, month, n_days), today)

    month_str_prefix = f"{year:04d}-{month:02d}"
    present = sum(1 for k, v in leave.items() if k.startswith(month_str_prefix) and v == "Present")
    leave_c = sum(1 for k, v in leave.items() if k.startswith(month_str_prefix) and v == "Leave")
    sunday  = sum(1 for k, v in leave.items() if k.startswith(month_str_prefix) and v == "Sunday")

    label = first_day.strftime("%B %Y")

    with ui.expansion(
        f"📅  {label}",
        value=expanded,
    ).props("dark").style(
        "background:#0f0f0f; border:1px solid #1e1e1e; border-radius:14px; "
        "margin-bottom:16px; overflow:hidden; color:#fff;"
    ):
        # Summary row
        with ui.row().style("gap:24px; padding:10px 4px 14px 4px;"):
            for lbl, val, col in [("Present", present, "#22c55e"),
                                   ("Leave",   leave_c, "#ef4444"),
                                   ("Sunday",  sunday,  "#f59e0b")]:
                with ui.column().style("align-items:center; gap:1px;"):
                    ui.label(str(val)).style(f"font-size:20px; font-weight:700; color:{col};")
                    ui.label(lbl).style("font-size:11px; color:#555;")

        # Weekday headers
        with ui.element("div").style(
            "display:grid; grid-template-columns:repeat(7,1fr); "
            "gap:4px; margin-bottom:4px; padding:0 2px;"
        ):
            for dh in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]:
                ui.label(dh).style(
                    "color:#444; font-size:10px; text-align:center; font-weight:600;"
                )

        # Calendar grid
        with ui.element("div").style(
            "display:grid; grid-template-columns:repeat(7,1fr); gap:4px; padding:0 2px 8px 2px;"
        ):
            # Empty placeholders before first day of month
            for _ in range(first_weekday):
                ui.element("div")

            cur = first_day
            while cur.month == month:
                ds = cur.isoformat()

                if cur > today or cur > end:
                    # Future date — faded placeholder
                    with ui.element("div").style(
                        "border-radius:8px; padding:8px 4px; text-align:center; opacity:0.15;"
                    ):
                        ui.label(str(cur.day)).style("color:#555; font-size:14px;")
                elif cur < start:
                    # Before joining date
                    with ui.element("div").style(
                        "border-radius:8px; padding:8px 4px; text-align:center; opacity:0.2;"
                    ):
                        ui.label(str(cur.day)).style("color:#333; font-size:14px;")
                else:
                    status = leave.get(ds, "")
                    cfg = {
                        "Present": ("#22c55e", "#052e16", "#22c55e33"),
                        "Leave":   ("#ef4444", "#2d0000", "#ef444433"),
                        "Sunday":  ("#f59e0b", "#1c1300", "#f59e0b33"),
                    }.get(status, ("#555", "#111", "#2a2a2a"))
                    color, bg, bd = cfg

                    is_td = (cur == today)
                    ring  = "outline:2px solid #3b82f6; outline-offset:2px;" if is_td else ""

                    with ui.element("div").style(
                        f"background:{bg}; border:1px solid {bd}; border-radius:8px; "
                        f"padding:8px 4px; text-align:center; {ring}"
                    ):
                        ui.label(str(cur.day)).style(
                            f"color:{color}; font-size:15px; font-weight:700; line-height:1.2;"
                        )
                        si = status[0] if status else "·"
                        ui.label(si).style(f"color:{color}88; font-size:9px;")

                cur += timedelta(days=1)


def _build_leave(user: dict, email: str) -> None:
    leave        = local_storage.load_leave(email)
    joining_date = str(user.get("JOINING DATE", ""))
    today        = date.today()
    cy, cm = today.year, today.month
    py, pm = (cy, cm - 1) if cm > 1 else (cy - 1, 12)

    # Overall summary card
    total_p = sum(1 for v in leave.values() if v == "Present")
    total_l = sum(1 for v in leave.values() if v == "Leave")
    total_s = sum(1 for v in leave.values() if v == "Sunday")

    with _card("margin-bottom:24px;"):
        _section_title("Overall Attendance Summary")
        with ui.row().style("gap:40px;"):
            for lbl, val, col in [("Present", total_p, "#22c55e"),
                                   ("Leave",   total_l, "#ef4444"),
                                   ("Sundays", total_s, "#f59e0b")]:
                with ui.column().style("align-items:center; gap:4px;"):
                    ui.label(str(val)).style(f"font-size:32px; font-weight:700; color:{col};")
                    ui.label(lbl).style("font-size:12px; color:#555;")

    # Legend
    with ui.row().style("gap:16px; margin-bottom:16px;"):
        for status, color in [("Present", "#22c55e"), ("Leave", "#ef4444"),
                               ("Sunday", "#f59e0b"), ("Today", "#3b82f6")]:
            with ui.row().style("align-items:center; gap:6px;"):
                ui.element("div").style(
                    f"width:12px;height:12px;border-radius:3px;background:{color}22;"
                    f"border:1px solid {color}55;"
                )
                ui.label(status).style(f"color:{color}; font-size:12px;")

    _leave_month(cy, cm, leave, joining_date, expanded=True)
    _leave_month(py, pm, leave, joining_date, expanded=False)


# ── Content router ────────────────────────────────────────────────────────────

def _render_content(key: str, user: dict, email: str) -> None:
    if key == "workplace":
        _build_workplace(user)
    elif key == "profile":
        _build_profile(user, email)
    elif key == "payroll":
        _build_payroll(user, email)
    elif key == "leave":
        _build_leave(user, email)
    elif key == "attendance":
        _coming_soon("Attendance")
    elif key == "announcements":
        _coming_soon("Announcements")
    elif key == "settings":
        _coming_soon("Settings")


# ── Dashboard page ────────────────────────────────────────────────────────────

@ui.page("/dashboard")
async def home_page() -> None:
    if not app.storage.user.get("logged_in"):
        ui.navigate.to("/login")
        return

    user  = app.storage.user.get("user_data", {})
    email = app.storage.user.get("email", "")
    first = user.get("FIRST NAME", "User")

    ui.add_css(DARK_CSS)
    ui.add_css(SIDEBAR_CSS)
    ui.add_css("""
        .dash-root { display:flex; width:100vw; height:100vh; overflow:hidden; background:#000; }
        .sidebar   { width:240px; flex-shrink:0; background:#080808; border-right:1px solid #1a1a1a; display:flex; flex-direction:column; height:100vh; overflow:hidden; }
        .sidebar-top    { padding:22px 16px 14px 16px; border-bottom:1px solid #1a1a1a; }
        .sidebar-nav    { flex:1; padding:10px 10px 0 10px; overflow-y:auto; display:flex; flex-direction:column; gap:2px; }
        .sidebar-bottom { padding:10px 12px 14px 12px; border-top:1px solid #1a1a1a; display:flex; flex-direction:column; gap:6px; }
        .content-area   { flex:1; overflow-y:auto; padding:32px 36px; background:#000; }
    """)

    selected     = {"key": "workplace"}
    item_els: dict[str, ui.element] = {}
    content_ref  = {"el": None}

    def activate(key: str) -> None:
        old = selected["key"]
        selected["key"] = key
        for k, el in item_els.items():
            if k == key:
                el.classes(add="active")
            elif k == old:
                el.classes(remove="active")
        content_ref["el"].clear()
        with content_ref["el"]:
            _render_content(key, user, email)

    def handle_logout() -> None:
        local_storage.record_out_time(email)
        local_storage.clear_session()
        app.storage.user.clear()
        ui.navigate.to("/login")

    lunch_state = local_storage.get_lunch_state(email)

    with ui.element("div").classes("dash-root"):

        # ── Sidebar ───────────────────────────────────────────────────────────
        with ui.element("div").classes("sidebar"):

            with ui.element("div").classes("sidebar-top"):
                with ui.row().style("align-items:center; gap:10px;"):
                    ui.icon("business").style("font-size:24px; color:#3b82f6;")
                    with ui.column().style("gap:1px;"):
                        ui.label("Office Mgmt").style(
                            "font-size:14px; font-weight:700; color:#fff; line-height:1.2;"
                        )
                        ui.label(first).style("font-size:12px; color:#555;")

            with ui.element("div").classes("sidebar-nav"):
                for item in NAV_ITEMS:
                    if item is None:
                        ui.separator().style("border-color:#1a1a1a; margin:6px 0;")
                        continue
                    key       = item["key"]
                    is_active = (key == selected["key"])
                    with ui.element("div").classes(
                        f"sidebar-item {'active' if is_active else ''}"
                    ).on("click", lambda k=key: activate(k)) as el:
                        ui.icon(item["icon"]).classes("icon")
                        ui.label(item["label"])
                    item_els[key] = el

            # ── Bottom: lunch toggle + logout ─────────────────────────────────
            with ui.element("div").classes("sidebar-bottom"):

                _at_lunch = (lunch_state == "at_lunch")
                lunch_btn = (
                    ui.button(
                        "↩  Return from Lunch" if _at_lunch else "🍽  Go for Lunch"
                    )
                    .props("flat")
                    .style(
                        "width:100%; border-radius:10px; height:40px; "
                        "font-size:13px; font-weight:600; " + (
                            "background:#2d1a00; color:#fbbf24; border:1px solid #f59e0b44;"
                            if _at_lunch else
                            "background:#0a2200; color:#86efac; border:1px solid #22c55e44;"
                        )
                    )
                )

                def handle_lunch() -> None:
                    cur = local_storage.get_lunch_state(email)
                    if cur == "working":
                        local_storage.record_lunch_out(email)
                        local_storage.set_lunch_state(email, "at_lunch")
                        lunch_btn.set_text("↩  Return from Lunch")
                        lunch_btn.style(
                            "width:100%; border-radius:10px; height:40px; "
                            "font-size:13px; font-weight:600; "
                            "background:#2d1a00; color:#fbbf24; border:1px solid #f59e0b44;"
                        )
                    else:
                        local_storage.record_lunch_in(email)
                        local_storage.set_lunch_state(email, "working")
                        lunch_btn.set_text("🍽  Go for Lunch")
                        lunch_btn.style(
                            "width:100%; border-radius:10px; height:40px; "
                            "font-size:13px; font-weight:600; "
                            "background:#0a2200; color:#86efac; border:1px solid #22c55e44;"
                        )

                lunch_btn.on("click", handle_lunch)

                with ui.element("div").classes("sidebar-item").style(
                    "color:#ef4444; margin-top:2px;"
                ).on("click", handle_logout):
                    ui.icon("logout").classes("icon").style("color:#ef4444;")
                    ui.label("Logout").style("color:#ef4444;")

        # ── Main content ──────────────────────────────────────────────────────
        with ui.element("div").classes("content-area") as content_el:
            _render_content("workplace", user, email)

    content_ref["el"] = content_el
