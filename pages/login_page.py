import asyncio
from nicegui import app, ui
from services import sheets, local_storage
from utils import validators
from utils.styles import DARK_CSS

_ADMIN_EMAIL    = "admin"
_ADMIN_PASSWORD = "admin"


def _redirect_by_stage(stage: int) -> None:
    stage = int(stage)
    if stage >= 4:
        ui.navigate.to("/dashboard")
    elif stage >= 2:
        ui.navigate.to("/policy")
    else:
        ui.navigate.to("/details")


def _do_session_login(session: dict) -> None:
    """Restore session from local storage and redirect."""
    app.storage.user["logged_in"]     = True
    app.storage.user["email"]         = session["email"]
    app.storage.user["profile_stage"] = session["profile_stage"]
    app.storage.user["user_data"]     = session.get("user_data", {})
    _redirect_by_stage(session["profile_stage"])


@ui.page("/")
@ui.page("/login")
async def login_page() -> None:
    # ── Auto-login: check if local session is still valid (< 8 h) ────────────
    if app.storage.user.get("logged_in"):
        _redirect_by_stage(app.storage.user.get("profile_stage", 1))
        return

    if local_storage.is_session_valid(max_hours=8):
        session = local_storage.load_session()
        if session:
            _do_session_login(session)
            return

    ui.add_css(DARK_CSS)

    # ── Layout ────────────────────────────────────────────────────────────────
    with ui.column().style(
        "width:100vw; min-height:100vh; background:#000; "
        "display:flex; align-items:center; justify-content:center;"
    ):
        with ui.element("div").style(
            "background:#0f0f0f; border:1px solid #1e1e1e; border-radius:20px; "
            "padding:48px 40px 40px 40px; width:400px; "
            "box-shadow:0 8px 40px rgba(0,0,0,0.8);"
        ):
            with ui.column().style("align-items:center; gap:4px; margin-bottom:36px;"):
                ui.icon("business").style("font-size:48px; color:#3b82f6;")
                ui.label("Office Management").style(
                    "font-size:24px; font-weight:700; color:#fff; letter-spacing:-0.5px;"
                )
                ui.label("Sign in to your account").style("font-size:13px; color:#666;")

            email_input = (
                ui.input(label="Email / Username", placeholder="you@company.com")
                .props("outlined dark")
                .style("width:100%; margin-bottom:14px;")
            )
            password_input = (
                ui.input(label="Password", password=True, password_toggle_button=True)
                .props("outlined dark")
                .style("width:100%;")
            )

            error_label = ui.label("").style(
                "color:#ef4444; font-size:13px; margin-top:8px; min-height:20px;"
            )

            login_btn = (
                ui.button("Login")
                .props("unelevated")
                .style(
                    "width:100%; margin-top:20px; height:44px; border-radius:10px; "
                    "background:#3b82f6; color:#fff; font-size:15px; font-weight:600;"
                )
            )

            with ui.row().style("justify-content:center; margin-top:20px;"):
                ui.label("New user?").style("color:#666; font-size:13px;")
                (
                    ui.button("Sign Up", on_click=lambda: ui.navigate.to("/signup"))
                    .props("flat dense")
                    .style("color:#3b82f6; font-size:13px; font-weight:600; padding:0 6px;")
                )

        # ── Handler ───────────────────────────────────────────────────────────
        async def handle_login() -> None:
            error_label.set_text("")
            email_val = email_input.value.strip()
            pwd_val   = password_input.value

            if not email_val or not pwd_val:
                error_label.set_text("Please fill in all fields.")
                return

            # ── Admin shortcut ─────────────────────────────────────────────────
            if email_val.lower() == _ADMIN_EMAIL and pwd_val == _ADMIN_PASSWORD:
                app.storage.user["logged_in"]     = True
                app.storage.user["email"]         = _ADMIN_EMAIL
                app.storage.user["profile_stage"] = 99   # admin sentinel
                app.storage.user["user_data"]     = {"ROLE": "Admin"}
                ui.navigate.to("/admin")
                return

            login_btn.props("loading")
            login_btn.disable()

            try:
                loop = asyncio.get_event_loop()
                row_idx, user = await loop.run_in_executor(
                    None, sheets.find_user, email_val
                )

                if not user:
                    error_label.set_text("No account found with this email.")
                    return

                if str(user.get("PASSWORD", "")).strip() != pwd_val:
                    error_label.set_text("Incorrect password.")
                    return

                stage     = int(user.get("PROFILE_STAGE", 1))
                user_dict = dict(user)

                # ── Set app session ────────────────────────────────────────────
                app.storage.user["logged_in"]     = True
                app.storage.user["email"]         = email_val
                app.storage.user["profile_stage"] = stage
                app.storage.user["user_data"]     = user_dict

                # ── Save local session ─────────────────────────────────────────
                local_storage.save_session(email_val, stage, user_dict)

                # ── Record attendance & punch-in (background) ─────────────────
                joining_date = str(user_dict.get("JOINING DATE", ""))
                loop.run_in_executor(None, local_storage.record_in_time, email_val)
                loop.run_in_executor(
                    None, local_storage.mark_attendance, email_val, joining_date
                )
                loop.run_in_executor(None, sheets.update_last_login, email_val)

                _redirect_by_stage(stage)

            except Exception as exc:
                error_label.set_text(f"Connection error: {exc}")
            finally:
                login_btn.props(remove="loading")
                login_btn.enable()

        login_btn.on("click", handle_login)
