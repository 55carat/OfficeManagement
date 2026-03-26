DARK_CSS = """
/* ── Global dark background ─────────────────────────────────────────── */
*, *::before, *::after { box-sizing: border-box; }
body, html {
    background: #000 !important;
    margin: 0; padding: 0;
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    color: #fff;
    overflow: hidden;
    height: 100%;
}
.nicegui-content { overflow: hidden !important; }
.q-page { overflow: hidden !important; min-height: unset !important; }
.q-page-container { overflow: hidden !important; }
.nicegui-content, .q-page, .q-layout__section--marginal { background: #000 !important; }

/* ── Quasar input dark overrides ────────────────────────────────────── */
.q-field__control { background: #1a1a1a !important; border-radius: 10px !important; }
.q-field__label { color: #888 !important; }
.q-field__native, .q-field__input, .q-field__prefix, .q-field__suffix { color: #fff !important; }
.q-field--outlined .q-field__control:before { border-color: #2a2a2a !important; border-radius: 10px !important; }
.q-field--outlined.q-field--focused .q-field__control:after { border-color: #3b82f6 !important; border-radius: 10px !important; }
.q-field--outlined.q-field--error .q-field__control:before { border-color: #ef4444 !important; border-radius: 10px !important; }
.q-field__bottom { color: #888 !important; }
.q-field__marginal { color: #888 !important; }

/* ── Scrollbar ───────────────────────────────────────────────────────── */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: #0a0a0a; }
::-webkit-scrollbar-thumb { background: #2a2a2a; border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #3a3a3a; }

/* ── Quasar card no default shadow ─────────────────────────────────── */
.q-card { background: transparent !important; box-shadow: none !important; }
"""

SIDEBAR_CSS = """
/* ── Sidebar specific ─────────────────────────────────────────────── */
.sidebar-item {
    padding: 10px 16px;
    border-radius: 8px;
    cursor: pointer;
    display: flex;
    align-items: center;
    gap: 12px;
    color: #aaa;
    font-size: 14px;
    transition: background 0.15s, color 0.15s;
    user-select: none;
}
.sidebar-item:hover { background: #1a1a1a; color: #fff; }
.sidebar-item.active { background: #1e3a5f; color: #60a5fa; }
.sidebar-item .icon { font-size: 20px; }
.sidebar-divider { border-color: #1e1e1e !important; margin: 6px 0 !important; }
"""
