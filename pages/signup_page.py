import asyncio
from nicegui import app, ui
from services import sheets
from utils import validators
from utils.styles import DARK_CSS


@ui.page("/signup")
async def signup_page() -> None:
    if app.storage.user.get("logged_in"):
        ui.navigate.to("/dashboard")
        return

    ui.add_css(DARK_CSS)

    with ui.column().style(
        "width:100vw; min-height:100vh; background:#000; "
        "display:flex; align-items:center; justify-content:center;"
    ):
        with ui.element("div").style(
            "background:#0f0f0f; border:1px solid #1e1e1e; border-radius:20px; "
            "padding:48px 40px 40px 40px; width:420px; "
            "box-shadow:0 8px 40px rgba(0,0,0,0.8);"
        ):
            # ── Header ────────────────────────────────────────────────────────
            with ui.column().style("align-items:center; gap:4px; margin-bottom:32px;"):
                ui.icon("person_add").style("font-size:48px; color:#3b82f6;")
                ui.label("Create Account").style(
                    "font-size:24px; font-weight:700; color:#fff;"
                )
                ui.label("Fill in your details to get started").style(
                    "font-size:13px; color:#666;"
                )

            # ── Fields ────────────────────────────────────────────────────────
            name_input = (
                ui.input(label="Full Name", placeholder="John Doe")
                .props("outlined dark")
                .style("width:100%; margin-bottom:14px;")
            )
            email_input = (
                ui.input(label="Email", placeholder="you@company.com")
                .props("outlined dark")
                .style("width:100%; margin-bottom:14px;")
            )
            password_input = (
                ui.input(label="Password", password=True, password_toggle_button=True)
                .props("outlined dark")
                .style("width:100%; margin-bottom:4px;")
            )
            ui.label("Minimum 8 characters").style("color:#555; font-size:12px; margin-bottom:4px;")

            error_label = ui.label("").style(
                "color:#ef4444; font-size:13px; margin-top:6px; min-height:20px;"
            )

            # ── Button ────────────────────────────────────────────────────────
            signup_btn = (
                ui.button("Create Account")
                .props("unelevated")
                .style(
                    "width:100%; margin-top:18px; height:44px; border-radius:10px; "
                    "background:#3b82f6; color:#fff; font-size:15px; font-weight:600;"
                )
            )

            # ── Back to login ─────────────────────────────────────────────────
            with ui.row().style("justify-content:center; margin-top:20px;"):
                ui.label("Already have an account?").style("color:#666; font-size:13px;")
                (
                    ui.button("Login", on_click=lambda: ui.navigate.to("/login"))
                    .props("flat dense")
                    .style("color:#3b82f6; font-size:13px; font-weight:600; padding:0 6px;")
                )

        # ── Handler ───────────────────────────────────────────────────────────
        async def handle_signup() -> None:
            error_label.set_text("")
            name  = name_input.value.strip()
            email = email_input.value.strip()
            pwd   = password_input.value.strip()

            # ── Validation ────────────────────────────────────────────────────
            if not name or not email or not pwd:
                error_label.set_text("Please fill in all fields.")
                return
            if not validators.is_valid_email(email):
                error_label.set_text("Enter a valid email address.")
                return
            valid_pwd, reason = validators.is_valid_password(pwd)
            if not valid_pwd:
                error_label.set_text(reason)
                return

            signup_btn.props("loading")
            signup_btn.disable()

            try:
                loop = asyncio.get_event_loop()
                _, existing = await loop.run_in_executor(None, sheets.find_user, email)

                if existing:
                    error_label.set_text(
                        "An account with this email already exists. Please login."
                    )
                    return

                await loop.run_in_executor(None, sheets.create_user, name, email, pwd)

                # ── Store session ─────────────────────────────────────────────
                app.storage.user["logged_in"]     = True
                app.storage.user["email"]         = email
                app.storage.user["profile_stage"] = 1
                app.storage.user["user_data"] = {
                    "FIRST NAME": name.split(" ", 1)[0],
                    "LAST NAME":  name.split(" ", 1)[1] if " " in name else "",
                    "EMAIL":      email,
                    "PROFILE_STAGE": 1,
                }

                ui.navigate.to("/details")

            except Exception as exc:
                error_label.set_text(f"Error: {exc}")
            finally:
                signup_btn.props(remove="loading")
                signup_btn.enable()

        signup_btn.on("click", handle_signup)
