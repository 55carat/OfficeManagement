"""Admin dashboard — /admin route. Access: email='admin', password='admin'."""
from __future__ import annotations
import asyncio

from nicegui import app, ui
from services import sheets, local_storage
from utils.styles import DARK_CSS, SIDEBAR_CSS

AVAILABLE_ROLES  = ["Order Processing", "Sales", "HR", "Data Entry", "Technical Support"]
ADMIN_NAV_ITEMS  = [
    {"key": "users",       "icon": "group",          "label": "Manage Users"},
    None,
    {"key": "gst",         "icon": "receipt_long",   "label": "Create GST"},
    {"key": "salary",      "icon": "calculate",      "label": "Generate Salary"},
    {"key": "work",        "icon": "assignment",     "label": "Assign Work"},
    {"key": "att_ov",      "icon": "fact_check",     "label": "Attendance Overview"},
    None,
    {"key": "reports",     "icon": "bar_chart",      "label": "Reports"},
    {"key": "settings",    "icon": "settings",       "label": "Settings"},
]

# Module-level cache — persists across page navigations within the same session
_CACHE: dict = {"users": [], "fetched": False}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _card(extra: str = "") -> ui.element:
    return ui.element("div").style(
        f"background:#0f0f0f; border:1px solid #1e1e1e; border-radius:16px; "
        f"padding:26px 28px; {extra}"
    )


def _section_title(text: str) -> None:
    ui.label(text).style(
        "font-size:11px; font-weight:700; letter-spacing:1.5px; "
        "color:#555; text-transform:uppercase; margin-bottom:16px; display:block;"
    )


def _coming_soon(label: str) -> None:
    with ui.column().style(
        "align-items:center; justify-content:center; padding:100px 0; gap:16px;"
    ):
        ui.icon("construction").style("font-size:64px; color:#2a2a2a;")
        ui.label(label).style("font-size:22px; font-weight:700; color:#333;")
        ui.label("Coming soon").style("font-size:14px; color:#444;")


# ── Users panel ───────────────────────────────────────────────────────────────

def _build_users(content_area: ui.element) -> None:
    """Render the users management panel."""
    with _card("margin-bottom:24px;"):
        with ui.row().style("align-items:center; justify-content:space-between; margin-bottom:20px;"):
            ui.label("All Employees").style("color:#fff; font-size:18px; font-weight:700;")
            refresh_btn = (
                ui.button("Refresh", icon="refresh")
                .props("unelevated dense")
                .style(
                    "background:#1a1a1a; color:#888; border:1px solid #2a2a2a; "
                    "border-radius:8px; padding:0 14px; height:36px;"
                )
            )

        # Search bar
        search_input = (
            ui.input(placeholder="Search by name or email…")
            .props("outlined dark dense")
            .style("width:100%; margin-bottom:16px;")
        )

        # Status / spinner area
        status_label = ui.label("").style("color:#666; font-size:13px;")
        users_container = ui.element("div").style("margin-top:8px;")

    def _render_users(users: list, search: str = "") -> None:
        """Render filtered user list into users_container."""
        users_container.clear()
        filtered = users
        if search:
            s = search.lower()
            filtered = [
                u for u in users
                if s in str(u.get("FIRST NAME", "")).lower()
                or s in str(u.get("LAST NAME",  "")).lower()
                or s in str(u.get("EMAIL",       "")).lower()
            ]
        status_label.set_text(
            f"{len(filtered)} employee{'s' if len(filtered) != 1 else ''} found"
        )
        with users_container:
            if not filtered:
                ui.label("No employees found").style("color:#444; font-size:14px; padding:20px 0;")
                return
            for u in filtered:
                _user_row(u, lambda: asyncio.ensure_future(
                    _fetch_and_render(search_input.value.strip())
                ))

    async def _fetch_and_render(search: str = "") -> None:
        """Fetch from Sheets, update cache, persist locally, then render."""
        status_label.set_text("Fetching from server…")
        users_container.clear()
        refresh_btn.props("loading")
        try:
            loop  = asyncio.get_event_loop()
            users = await loop.run_in_executor(None, sheets.get_all_users)
            _CACHE["users"]   = users
            _CACHE["fetched"] = True
            # Persist to encrypted local cache for fast subsequent loads
            await loop.run_in_executor(None, local_storage.save_admin_users, users)
            _render_users(users, search)
        except Exception as exc:
            status_label.set_text(f"Error: {exc}")
        finally:
            refresh_btn.props(remove="loading")

    # ── On panel open: load from local cache if available, else show placeholder ──
    cached = local_storage.load_admin_users()
    if cached:
        _CACHE["users"]   = cached
        _CACHE["fetched"] = True
        _render_users(cached)
    else:
        status_label.set_text("Click Refresh to load employees")

    # Search filters the in-memory cache (no Sheets call)
    search_input.on("keyup", lambda: _render_users(
        _CACHE["users"], search_input.value.strip()
    ) if _CACHE["fetched"] else None)

    # Refresh always re-fetches from Sheets
    refresh_btn.on("click", lambda: asyncio.ensure_future(
        _fetch_and_render(search_input.value.strip())
    ))


def _user_row(u: dict, refresh_cb) -> None:
    first  = str(u.get("FIRST NAME", ""))
    last   = str(u.get("LAST NAME",  ""))
    name   = f"{first} {last}".strip() or "—"
    email  = str(u.get("EMAIL",  ""))
    role   = str(u.get("ROLE",   "Employee"))
    active = str(u.get("ACTIVE", "")).upper() == "TRUE"

    with ui.element("div").style(
        "background:#0a0a0a; border:1px solid #1a1a1a; border-radius:12px; "
        "padding:16px 20px; margin-bottom:10px;"
    ):
        with ui.row().style(
            "align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px;"
        ):
            # User info
            with ui.row().style("align-items:center; gap:14px;"):
                with ui.element("div").style(
                    "width:42px; height:42px; border-radius:50%; background:#1e3a5f; "
                    "display:flex; align-items:center; justify-content:center; flex-shrink:0;"
                ):
                    ui.icon("person").style("font-size:22px; color:#60a5fa;")
                with ui.column().style("gap:2px;"):
                    ui.label(name).style("color:#fff; font-size:14px; font-weight:600;")
                    ui.label(email).style("color:#666; font-size:12px;")

            # Role badge + status
            with ui.row().style("align-items:center; gap:10px;"):
                s_col  = "#22c55e" if active else "#ef4444"
                s_text = "Active"  if active else "Inactive"
                with ui.element("div").style(
                    f"background:{s_col}22; border-radius:20px; padding:3px 10px;"
                ):
                    ui.label(s_text).style(
                        f"color:{s_col}; font-size:11px; font-weight:600;"
                    )
                with ui.element("div").style(
                    "background:#1e3a5f; border-radius:20px; padding:3px 10px;"
                ):
                    ui.label(role).style("color:#60a5fa; font-size:11px; font-weight:600;")

            # Action buttons
            with ui.row().style("gap:8px;"):
                # Change Password
                (
                    ui.button("Password", icon="lock")
                    .props("dense unelevated")
                    .style(
                        "background:#1a1a1a; color:#888; border:1px solid #2a2a2a; "
                        "border-radius:8px; padding:0 10px; height:32px; font-size:12px;"
                    )
                    .on("click", lambda e=email, r=refresh_cb: _dlg_change_password(e, r))
                )
                # Assign Role
                (
                    ui.button("Role", icon="badge")
                    .props("dense unelevated")
                    .style(
                        "background:#1a1a1a; color:#888; border:1px solid #2a2a2a; "
                        "border-radius:8px; padding:0 10px; height:32px; font-size:12px;"
                    )
                    .on("click", lambda e=email, cur=role, r=refresh_cb: _dlg_assign_role(e, cur, r))
                )
                # Delete
                (
                    ui.button("Delete", icon="delete")
                    .props("dense unelevated")
                    .style(
                        "background:#1a0000; color:#ef4444; border:1px solid #ef444422; "
                        "border-radius:8px; padding:0 10px; height:32px; font-size:12px;"
                    )
                    .on("click", lambda e=email, n=name, r=refresh_cb: _dlg_delete(e, n, r))
                )


def _dlg_change_password(email: str, refresh_cb) -> None:
    with ui.dialog().props("persistent") as dlg, ui.card().style(
        "background:#111; border:1px solid #2a2a2a; border-radius:16px; "
        "padding:28px; min-width:360px;"
    ):
        ui.label("Change Password").style("color:#fff; font-size:18px; font-weight:700; margin-bottom:16px;")
        ui.label(email).style("color:#666; font-size:13px; margin-bottom:16px;")
        pwd_in = (
            ui.input("New Password", password=True, password_toggle_button=True)
            .props("outlined dark")
            .style("width:100%;")
        )
        err = ui.label("").style("color:#ef4444; font-size:12px; margin-top:6px; min-height:18px;")

        async def do_change():
            if len(pwd_in.value) < 6:
                err.set_text("Minimum 6 characters.")
                return
            save_btn.props("loading")
            save_btn.disable()
            try:
                loop = asyncio.get_event_loop()
                ok   = await loop.run_in_executor(
                    None, sheets.admin_update_password, email, pwd_in.value
                )
                if ok:
                    dlg.close()
                    ui.notify("Password updated", type="positive")
                    refresh_cb()
                else:
                    err.set_text("Failed. User not found.")
            except Exception as exc:
                err.set_text(str(exc))
            finally:
                save_btn.props(remove="loading")
                save_btn.enable()

        with ui.row().style("gap:10px; margin-top:18px;"):
            ui.button("Cancel", on_click=dlg.close).props("flat").style("color:#555; flex:1;")
            save_btn = (
                ui.button("Save")
                .props("unelevated")
                .style("background:#3b82f6; color:#fff; flex:2; border-radius:8px;")
                .on("click", do_change)
            )

    dlg.open()


def _dlg_assign_role(email: str, current_role: str, refresh_cb) -> None:
    with ui.dialog().props("persistent") as dlg, ui.card().style(
        "background:#111; border:1px solid #2a2a2a; border-radius:16px; "
        "padding:28px; min-width:360px;"
    ):
        ui.label("Assign Role").style("color:#fff; font-size:18px; font-weight:700; margin-bottom:16px;")
        ui.label(email).style("color:#666; font-size:13px; margin-bottom:16px;")
        # Ensure the select's value is one of the available options; otherwise leave empty
        initial_value = current_role if current_role in AVAILABLE_ROLES else None
        role_sel = (
            ui.select(AVAILABLE_ROLES, value=initial_value, label="Select Role")
            .props("outlined dark")
            .style("width:100%;")
        )
        err = ui.label("").style("color:#ef4444; font-size:12px; margin-top:6px; min-height:18px;")

        async def do_assign():
            save_btn.props("loading")
            save_btn.disable()
            try:
                loop = asyncio.get_event_loop()
                ok   = await loop.run_in_executor(
                    None, sheets.admin_update_role, email, role_sel.value
                )
                if ok:
                    dlg.close()
                    ui.notify(f"Role set to {role_sel.value}", type="positive")
                    refresh_cb()
                else:
                    err.set_text("Failed. User not found.")
            except Exception as exc:
                err.set_text(str(exc))
            finally:
                save_btn.props(remove="loading")
                save_btn.enable()

        with ui.row().style("gap:10px; margin-top:18px;"):
            ui.button("Cancel", on_click=dlg.close).props("flat").style("color:#555; flex:1;")
            save_btn = (
                ui.button("Assign")
                .props("unelevated")
                .style("background:#3b82f6; color:#fff; flex:2; border-radius:8px;")
                .on("click", do_assign)
            )

    dlg.open()


def _dlg_delete(email: str, name: str, refresh_cb) -> None:
    with ui.dialog().props("persistent") as dlg, ui.card().style(
        "background:#111; border:1px solid #2a2a2a; border-radius:16px; "
        "padding:28px; min-width:360px;"
    ):
        ui.label("Delete Employee").style(
            "color:#ef4444; font-size:18px; font-weight:700; margin-bottom:12px;"
        )
        ui.label(
            f"Are you sure you want to permanently delete {name} ({email})? "
            "This cannot be undone."
        ).style("color:#aaa; font-size:13px; line-height:1.6; margin-bottom:20px;")
        err = ui.label("").style("color:#ef4444; font-size:12px; min-height:18px;")

        async def do_delete():
            del_btn.props("loading")
            del_btn.disable()
            try:
                loop = asyncio.get_event_loop()
                ok   = await loop.run_in_executor(
                    None, sheets.admin_delete_user, email
                )
                if ok:
                    dlg.close()
                    ui.notify(f"{name} deleted", type="warning")
                    refresh_cb()
                else:
                    err.set_text("Failed. User not found.")
            except Exception as exc:
                err.set_text(str(exc))
            finally:
                del_btn.props(remove="loading")
                del_btn.enable()

        with ui.row().style("gap:10px; margin-top:10px;"):
            ui.button("Cancel", on_click=dlg.close).props("flat").style("color:#555; flex:1;")
            del_btn = (
                ui.button("Delete")
                .props("unelevated")
                .style("background:#7f1d1d; color:#ef4444; flex:2; border-radius:8px;")
                .on("click", do_delete)
            )

    dlg.open()


# ── Admin page ────────────────────────────────────────────────────────────────

@ui.page("/admin")
async def admin_dashboard() -> None:
    if not (
        app.storage.user.get("logged_in")
        and app.storage.user.get("profile_stage") == 99
    ):
        ui.navigate.to("/login")
        return

    ui.add_css(DARK_CSS)
    ui.add_css(SIDEBAR_CSS)
    ui.add_css("""
        .admin-root { display:flex; width:100vw; height:100vh; overflow:hidden; background:#000; }
        .sidebar { width:240px; flex-shrink:0; background:#080808; border-right:1px solid #1a1a1a; display:flex; flex-direction:column; height:100vh; overflow:hidden; }
        .sidebar-top  { padding:22px 16px 14px 16px; border-bottom:1px solid #1a1a1a; }
        .sidebar-nav  { flex:1; padding:10px 10px 0 10px; overflow-y:auto; display:flex; flex-direction:column; gap:2px; }
        .sidebar-bottom { padding:10px 12px 14px 12px; border-top:1px solid #1a1a1a; }
        .content-area { flex:1; overflow-y:auto; padding:32px 36px; background:#000; }
        .admin-badge  { background:#ef444433; border:1px solid #ef444444; border-radius:20px; padding:2px 10px; display:inline-block; }
    """)

    selected     = {"key": "users"}
    item_els: dict[str, ui.element] = {}
    content_ref  = {"el": None}

    def activate(key: str, el_ref: ui.element | None = None) -> None:
        old = selected["key"]
        selected["key"] = key
        for k, el in item_els.items():
            if k == key:
                el.classes(add="active")
            elif k == old:
                el.classes(remove="active")
        content_ref["el"].clear()
        with content_ref["el"]:
            _render_admin_content(key, content_ref["el"])

    def _render_admin_content(key: str, container: ui.element) -> None:
        if key == "users":
            _build_users(container)
        else:
            label_map = {
                "gst":      "Create GST",
                "salary":   "Generate Salary",
                "work":     "Assign Work",
                "att_ov":   "Attendance Overview",
                "reports":  "Reports",
                "settings": "Settings",
            }
            _coming_soon(label_map.get(key, key.title()))

    def handle_logout() -> None:
        app.storage.user.clear()
        ui.navigate.to("/login")

    with ui.element("div").classes("admin-root"):

        # ── Sidebar ───────────────────────────────────────────────────────────
        with ui.element("div").classes("sidebar"):

            with ui.element("div").classes("sidebar-top"):
                with ui.row().style("align-items:center; gap:10px;"):
                    ui.icon("admin_panel_settings").style("font-size:24px; color:#ef4444;")
                    with ui.column().style("gap:2px;"):
                        ui.label("Admin Panel").style(
                            "font-size:14px; font-weight:700; color:#fff;"
                        )
                        with ui.element("span").classes("admin-badge"):
                            ui.label("Administrator").style(
                                "color:#ef4444; font-size:10px; font-weight:700;"
                            )

            with ui.element("div").classes("sidebar-nav"):
                for item in ADMIN_NAV_ITEMS:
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

            with ui.element("div").classes("sidebar-bottom"):
                with ui.element("div").classes("sidebar-item").style(
                    "color:#ef4444;"
                ).on("click", handle_logout):
                    ui.icon("logout").classes("icon").style("color:#ef4444;")
                    ui.label("Logout").style("color:#ef4444;")

        # ── Content area ──────────────────────────────────────────────────────
        with ui.element("div").classes("content-area") as content_el:
            _build_users(content_el)

    content_ref["el"] = content_el
