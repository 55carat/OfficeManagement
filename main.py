"""
Office Management System — entry point.
Run with:  python main.py
"""
import sys
import os
from pathlib import Path

# Project root on path first
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ── Redirect NiceGUI's internal storage to an obscure folder name ─────────────
# Tried against NiceGUI 1.x and 2.x; silently ignored if API differs.
try:
    import nicegui.globals as _ng          # NiceGUI 1.x
    if hasattr(_ng, "storage_path"):
        _ng.storage_path = Path("._wk")
except Exception:
    pass

try:
    from nicegui import core as _nc        # NiceGUI 2.x+
    if hasattr(_nc, "storage_path"):
        _nc.storage_path = Path("._wk")
except Exception:
    pass

from nicegui import app, ui               # noqa: E402

# ── Native window (maximized desktop, like VSCode) ────────────────────────────
app.native.window_args["maximized"] = True
app.native.window_args["min_size"]  = (800, 600)
app.native.start_args["debug"]      = False

# ── Register pages (imports trigger @ui.page decorators) ─────────────────────
import pages.login_page       # noqa: F401, E402
import pages.signup_page      # noqa: F401, E402
import pages.details_page     # noqa: F401, E402
import pages.policy_page      # noqa: F401, E402
import pages.home_page        # noqa: F401, E402
import pages.admin_dashboard  # noqa: F401, E402

# ── Launch ────────────────────────────────────────────────────────────────────
if __name__ in {"__main__", "__mp_main__"}:
    ui.run(
        native=True,
        title="Office Management System",
        favicon="🏢",
        storage_secret="office_mgmt_s3cr3t_k3y_2024",
        window_size=(1280, 720),
        reload=False,
        show=False,
    )
