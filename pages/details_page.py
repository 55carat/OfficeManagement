import asyncio
from nicegui import app, ui
from services import sheets
from utils import validators
from utils.styles import DARK_CSS


# ── Real-time validation border helpers ───────────────────────────────────────
# Use pure CSS classes to avoid NiceGUI's internal error-prop KeyError bug.

def _v_phone(inp: ui.input) -> ui.input:
    """Attach live validation: red border if invalid, green if valid, neutral if empty."""
    def _check():
        v = inp.value.strip()
        if not v:
            inp.classes(remove="inp-error inp-valid")
        elif validators.is_valid_phone(v):
            inp.classes(remove="inp-error")
            inp.classes(add="inp-valid")
        else:
            inp.classes(remove="inp-valid")
            inp.classes(add="inp-error")
    inp.on("keyup", _check)
    return inp


def _v_aadhar(inp: ui.input) -> ui.input:
    """Attach live Aadhar validation."""
    def _check():
        v = inp.value.strip().replace(" ", "")
        if not v:
            inp.classes(remove="inp-error inp-valid")
        elif validators.is_valid_aadhar(v):
            inp.classes(remove="inp-error")
            inp.classes(add="inp-valid")
        else:
            inp.classes(remove="inp-valid")
            inp.classes(add="inp-error")
    inp.on("keyup", _check)
    return inp


@ui.page("/details")
async def details_page() -> None:
    if not app.storage.user.get("logged_in"):
        ui.navigate.to("/login")
        return

    email = app.storage.user.get("email", "")
    user  = app.storage.user.get("user_data", {})

    # Pre-fill known values from session (name set during signup)
    prefill_first = str(user.get("FIRST NAME", ""))
    prefill_last  = str(user.get("LAST NAME",  ""))

    ui.add_css(DARK_CSS)
    ui.add_css("""
        .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }

        /* Green border when input is valid */
        .inp-valid.q-field--outlined.q-field--dark .q-field__control:before {
            border-color: #22c55e !important;
            border-width: 2px !important;
        }
        .inp-valid.q-field--outlined.q-field--dark.q-field--focused .q-field__control:after {
            border-color: #22c55e !important;
        }
        .inp-valid .q-field__label { color: #22c55e !important; }

        /* Red border when input is invalid */
        .inp-error.q-field--outlined.q-field--dark .q-field__control:before {
            border-color: #ef4444 !important;
            border-width: 2px !important;
        }
        .inp-error.q-field--outlined.q-field--dark.q-field--focused .q-field__control:after {
            border-color: #ef4444 !important;
        }
        .inp-error .q-field__label { color: #ef4444 !important; }
    """)

    with ui.column().style(
        "width:100vw; height:100vh; background:#000; "
        "display:flex; align-items:center; justify-content:center; padding:40px 20px; overflow:auto;"
    ):
        with ui.element("div").style(
            "background:#0f0f0f; border:1px solid #1e1e1e; border-radius:20px; "
            "padding:40px 40px 36px 40px; width:520px; max-width:100%; "
            "box-shadow:0 8px 40px rgba(0,0,0,0.8);"
        ):
            # Header
            with ui.row().style(
                "align-items:center; justify-content:space-between; margin-bottom:6px;"
            ):
                with ui.column().style("gap:2px;"):
                    ui.label("Personal Details").style(
                        "font-size:22px; font-weight:700; color:#fff;"
                    )
                    ui.label("Complete your profile information").style(
                        "font-size:13px; color:#666;"
                    )
                with ui.element("div").style(
                    "background:#1e3a5f; border-radius:20px; padding:4px 12px;"
                ):
                    ui.label("Step 1 of 3").style(
                        "color:#60a5fa; font-size:12px; font-weight:600;"
                    )

            ui.separator().style("border-color:#1e1e1e; margin:16px 0;")

            # ── Personal Info ──────────────────────────────────────────────────
            ui.label("PERSONAL INFO").style(
                "font-size:11px; font-weight:600; letter-spacing:1px; "
                "color:#555; margin-bottom:10px; display:block;"
            )
            with ui.element("div").classes("two-col"):
                # First name pre-filled from signup — read-only appearance but editable
                first_name = (
                    ui.input(label="First Name", value=prefill_first)
                    .props("outlined dark")
                    .style("width:100%;")
                )
                # Last name gets autofocus — cursor lands here
                last_name = (
                    ui.input(label="Last Name", value=prefill_last)
                    .props("outlined dark autofocus")
                    .style("width:100%;")
                )

            # Email read-only
            (
                ui.input(label="Email", value=email)
                .props("outlined dark readonly")
                .style("width:100%; opacity:0.6; margin-top:12px;")
            )

            # Aadhar — real-time validation (green when 12 digits)
            with ui.element("div").style("margin-top:12px;"):
                aadhar = _v_aadhar(
                    ui.input(label="Aadhar Number", placeholder="12-digit number")
                    .props("outlined dark")
                    .style("width:100%;")
                )

            with ui.element("div").style("margin-top:12px;"):
                address = (
                    ui.textarea(label="Address")
                    .props("outlined dark rows=2")
                    .style("width:100%;")
                )

            # Phone — real-time validation (green when 10 valid digits)
            with ui.element("div").style("margin-top:12px;"):
                primary_no = _v_phone(
                    ui.input(label="Primary Mobile No.", placeholder="10-digit number")
                    .props("outlined dark")
                    .style("width:100%;")
                )

            with ui.element("div").style("margin-top:12px;"):
                guardian_no = _v_phone(
                    ui.input(label="Guardian / Emergency Number", placeholder="10-digit number")
                    .props("outlined dark")
                    .style("width:100%;")
                )

            # ── Bank Details ───────────────────────────────────────────────────
            ui.label("BANK DETAILS").style(
                "font-size:11px; font-weight:600; letter-spacing:1px; color:#555; "
                "margin-top:20px; margin-bottom:10px; display:block;"
            )
            with ui.element("div").style("margin-bottom:12px;"):
                bank_name = (
                    ui.input(label="Bank Name", placeholder="e.g. State Bank of India")
                    .props("outlined dark")
                    .style("width:100%;")
                )
            with ui.element("div").classes("two-col"):
                ifsc = (
                    ui.input(label="IFSC Code", placeholder="e.g. SBIN0001234")
                    .props("outlined dark")
                    .style("width:100%;")
                )
                acc_number = (
                    ui.input(label="Account Number", placeholder="Bank account number")
                    .props("outlined dark")
                    .style("width:100%;")
                )

            # ── Error / Buttons ────────────────────────────────────────────────
            error_label = ui.label("").style(
                "color:#ef4444; font-size:13px; margin-top:14px; min-height:18px;"
            )

            with ui.row().style("gap:10px; margin-top:18px;"):
                (
                    ui.button("Skip for now", on_click=lambda: _handle_skip())
                    .props("flat")
                    .style(
                        "color:#555; font-size:13px; flex:1; height:44px; border-radius:10px;"
                    )
                )
                submit_btn = (
                    ui.button("Save & Continue")
                    .props("unelevated")
                    .style(
                        "background:#3b82f6; color:#fff; font-size:14px; font-weight:600; "
                        "flex:2; height:44px; border-radius:10px;"
                    )
                )

        # ── Handlers ──────────────────────────────────────────────────────────
        async def _handle_skip() -> None:
            app.storage.user["profile_stage"] = 2
            asyncio.get_event_loop().run_in_executor(None, sheets.set_stage, email, 2)
            ui.navigate.to("/policy")

        async def handle_submit() -> None:
            error_label.set_text("")

            fn       = first_name.value.strip()
            ln       = last_name.value.strip()
            ph       = primary_no.value.strip()
            gn       = guardian_no.value.strip()
            ad       = aadhar.value.strip()
            ifsc_val = ifsc.value.strip().upper()
            acc_val  = acc_number.value.strip()
            bk       = bank_name.value.strip()
            addr     = address.value.strip()

            if not fn:
                error_label.set_text("First name is required.")
                return
            if ph and not validators.is_valid_phone(ph):
                error_label.set_text("Enter a valid 10-digit mobile number.")
                return
            if gn and not validators.is_valid_phone(gn):
                error_label.set_text("Enter a valid 10-digit guardian number.")
                return
            if ph and gn and ph == gn:
                error_label.set_text("Guardian number must be different from primary number.")
                return
            if ad and not validators.is_valid_aadhar(ad):
                error_label.set_text("Aadhar must be 12 digits.")
                return
            if ifsc_val and not validators.is_valid_ifsc(ifsc_val):
                error_label.set_text("Enter a valid IFSC code (e.g. SBIN0001234).")
                return

            submit_btn.props("loading")
            submit_btn.disable()

            try:
                loop = asyncio.get_event_loop()
                ok   = await loop.run_in_executor(
                    None, sheets.update_details, email,
                    {
                        "first_name":  fn, "last_name":   ln,
                        "aadhar":      ad, "address":     addr,
                        "bank_name":   bk, "ifsc":        ifsc_val,
                        "acc_number":  acc_val, "primary_no":  ph,
                        "guardian_no": gn,
                    },
                )

                if ok:
                    app.storage.user["profile_stage"] = 2
                    # Update ALL saved fields back into session so profile shows correct data
                    ud = dict(app.storage.user.get("user_data", {}))
                    ud.update({
                        "FIRST NAME":     fn,
                        "LAST NAME":      ln,
                        "AADHAR NUMBER":  ad,
                        "ADDRESS":        addr,
                        "BANK NAME":      bk,
                        "IFSC CODE":      ifsc_val,
                        "ACC NUMBER":     acc_val,
                        "PRIMARY NO.":    ph,
                        "GUARDIAN NUMBER": gn,
                        "PROFILE_STAGE":  2,
                    })
                    app.storage.user["user_data"] = ud
                    ui.navigate.to("/policy")
                else:
                    error_label.set_text("Could not save details. Please try again.")

            except Exception as exc:
                error_label.set_text(f"Error: {exc}")
            finally:
                submit_btn.props(remove="loading")
                submit_btn.enable()

        submit_btn.on("click", handle_submit)
