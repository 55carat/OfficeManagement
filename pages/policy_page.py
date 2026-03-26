import asyncio
from nicegui import app, ui
from services import sheets
from utils.styles import DARK_CSS

try:
    from policy_content import POLICY_TEXT
except ImportError:
    POLICY_TEXT = "Policy content not available. Please add content to policy_content.py"


@ui.page("/policy")
async def policy_page() -> None:
    if not app.storage.user.get("logged_in"):
        ui.navigate.to("/login")
        return

    email         = app.storage.user.get("email", "")
    current_stage = int(app.storage.user.get("profile_stage", 1))

    # ── Fire-and-forget stage update (non-blocking — never awaited) ───────────
    if current_stage < 3:
        app.storage.user["profile_stage"] = 3
        asyncio.get_event_loop().run_in_executor(None, sheets.set_stage, email, 3)

    ui.add_css(DARK_CSS)
    ui.add_css("""
        .policy-box {
            background: #0a0a0a; border: 1px solid #1e1e1e; border-radius: 12px;
            padding: 24px 28px; height: 340px; overflow-y: auto;
            font-size: 13.5px; line-height: 1.8; color: #ccc; white-space: pre-wrap;
        }
        .q-checkbox__label { color: #ccc !important; font-size: 14px; }
        .q-checkbox__bg { border-color: #555 !important; border-radius: 4px !important; }
        .q-checkbox--truthy .q-checkbox__bg {
            background: #3b82f6 !important; border-color: #3b82f6 !important;
        }
    """)

    # ── Mutable reference so checkbox on_change can control the button ────────
    _refs = {"continue_btn": None}

    def _on_checkbox_change(e) -> None:
        btn = _refs["continue_btn"]
        if btn is None:
            return
        if e.value:
            btn.props(remove="disable")
            btn.style(
                "background:#3b82f6; color:#fff; font-size:14px; font-weight:600; "
                "flex:2; height:44px; border-radius:10px; opacity:1; cursor:pointer;"
            )
        else:
            btn.props("disable")
            btn.style(
                "background:#3b82f6; color:#fff; font-size:14px; font-weight:600; "
                "flex:2; height:44px; border-radius:10px; opacity:0.35; cursor:not-allowed;"
            )

    with ui.column().style(
        "width:100vw; min-height:100vh; background:#000; "
        "display:flex; align-items:center; justify-content:center; padding:40px 20px;"
    ):
        with ui.element("div").style(
            "background:#0f0f0f; border:1px solid #1e1e1e; border-radius:20px; "
            "padding:40px 40px 36px 40px; width:620px; max-width:100%; "
            "box-shadow:0 8px 40px rgba(0,0,0,0.8);"
        ):
            # Header
            with ui.row().style(
                "align-items:center; justify-content:space-between; margin-bottom:6px;"
            ):
                with ui.column().style("gap:2px;"):
                    ui.label("Company Policy").style(
                        "font-size:22px; font-weight:700; color:#fff;"
                    )
                    ui.label("Please read and accept the policy to continue").style(
                        "font-size:13px; color:#666;"
                    )
                with ui.element("div").style(
                    "background:#1e3a5f; border-radius:20px; padding:4px 12px;"
                ):
                    ui.label("Step 2 of 3").style(
                        "color:#60a5fa; font-size:12px; font-weight:600;"
                    )

            ui.separator().style("border-color:#1e1e1e; margin:16px 0;")

            # Policy text
            with ui.element("div").classes("policy-box"):
                ui.label(POLICY_TEXT)

            # ── Checkbox (defined with on_change= so callback fires reliably) ─
            accept_cb = ui.checkbox(
                "I have read and agree to the company's attendance & payroll policy",
                on_change=_on_checkbox_change,
            ).style("color:#ccc; margin-top:20px;")

            error_label = ui.label("").style(
                "color:#ef4444; font-size:13px; margin-top:8px; min-height:18px;"
            )

            # Buttons
            with ui.row().style("gap:10px; margin-top:18px;"):
                (
                    ui.button("Skip for now")
                    .props("flat")
                    .style(
                        "color:#555; font-size:13px; flex:1; height:44px; border-radius:10px;"
                    )
                    .on("click", lambda: _handle_skip())
                )
                continue_btn = (
                    ui.button("Accept & Continue")
                    .props("unelevated disable")
                    .style(
                        "background:#3b82f6; color:#fff; font-size:14px; font-weight:600; "
                        "flex:2; height:44px; border-radius:10px; opacity:0.35; cursor:not-allowed;"
                    )
                )

        # ── Wire the mutable reference now that the button exists ─────────────
        _refs["continue_btn"] = continue_btn

        # ── Handlers ──────────────────────────────────────────────────────────
        def _handle_skip() -> None:
            app.storage.user["profile_stage"] = 3
            ui.navigate.to("/dashboard")

        async def handle_continue() -> None:
            if not accept_cb.value:
                error_label.set_text("Please accept the policy to continue.")
                return

            continue_btn.props("loading")
            continue_btn.disable()
            error_label.set_text("")

            try:
                loop = asyncio.get_event_loop()
                ok   = await loop.run_in_executor(None, sheets.accept_policy, email)

                if ok:
                    app.storage.user["profile_stage"] = 4
                    ud = dict(app.storage.user.get("user_data", {}))
                    ud.update({"Policy Accepted": "TRUE", "PROFILE_STAGE": 4})
                    app.storage.user["user_data"] = ud
                    ui.navigate.to("/dashboard")
                else:
                    error_label.set_text("Could not save. Please try again.")

            except Exception as exc:
                error_label.set_text(f"Error: {exc}")
            finally:
                continue_btn.props(remove="loading")
                continue_btn.enable()

        continue_btn.on("click", handle_continue)
