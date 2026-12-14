"""
Nexus AI - Light-Mode Chatbot UI with Working SQLite Chat History Sidebar,
Interactive LangGraph Execution Diagram, HITL Approval, and Self-Contained Examples.
"""

INDEX_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Nexus AI</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Fira+Code:wght@400;500&display=swap" rel="stylesheet" />
  <script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
  <style>
    :root {
      --bg-page: #ffffff;
      --bg-sidebar: #f8fafc;
      --bg-subtle: #f8fafc;
      --bg-muted: #f1f5f9;
      --border: #e2e8f0;
      --border-strong: #cbd5e1;
      --text-main: #0f172a;
      --text-secondary: #475569;
      --text-muted: #64748b;
      --accent: #2563eb;
      --accent-soft: #eff6ff;
      --accent-border: #bfdbfe;
      --emerald: #059669;
      --emerald-soft: #ecfdf5;
      --emerald-border: #a7f3d0;
      --amber: #d97706;
      --amber-soft: #fffbeb;
      --amber-border: #fde68a;
      --violet: #7c3aed;
      --violet-soft: #f5f3ff;
      --violet-border: #ddd6fe;
      --red: #dc2626;
      --red-soft: #fef2f2;
      --red-border: #fecaca;
      --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.04);
      --shadow-md: 0 6px 24px rgba(15, 23, 42, 0.06);
    }

    * { box-sizing: border-box; margin: 0; padding: 0; }

    html, body {
      height: 100%;
      background: var(--bg-page);
      color: var(--text-main);
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      -webkit-font-smoothing: antialiased;
    }

    .app-layout {
      display: flex;
      height: 100vh;
      width: 100%;
      overflow: hidden;
    }

    /* Left Chat History Sidebar */
    .sidebar {
      width: 260px;
      flex-shrink: 0;
      background: var(--bg-sidebar);
      border-right: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      height: 100%;
      transition: margin-left 0.2s ease, width 0.2s ease;
      z-index: 40;
    }

    .sidebar.collapsed {
      width: 0;
      min-width: 0;
      overflow: hidden;
      border-right: none;
    }

    .sidebar-header {
      height: 52px;
      padding: 0 14px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-shrink: 0;
    }

    .brand {
      display: inline-flex;
      align-items: center;
      gap: 9px;
      text-decoration: none;
      color: var(--text-main);
    }

    .brand-mark {
      width: 26px;
      height: 26px;
      border-radius: 7px;
      background: #0f172a;
      color: #ffffff;
      display: flex;
      align-items: center;
      justify-content: center;
      font-weight: 700;
      font-size: 13px;
    }

    .brand-title {
      font-size: 14.5px;
      font-weight: 600;
      letter-spacing: -0.015em;
    }

    .icon-btn {
      width: 30px;
      height: 30px;
      border-radius: 7px;
      border: 1px solid transparent;
      background: transparent;
      color: var(--text-secondary);
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      font-size: 15px;
      transition: background 0.15s, color 0.15s, border-color 0.15s;
    }

    .icon-btn:hover {
      background: var(--bg-muted);
      color: var(--text-main);
      border-color: var(--border);
    }

    .sidebar-new-wrap {
      padding: 4px 12px 10px;
      flex-shrink: 0;
    }

    .new-chat-btn {
      width: 100%;
      height: 36px;
      padding: 0 12px;
      border-radius: 9px;
      border: 1px solid var(--border);
      background: #ffffff;
      color: var(--text-main);
      font-size: 13px;
      font-weight: 500;
      cursor: pointer;
      display: flex;
      align-items: center;
      gap: 8px;
      box-shadow: var(--shadow-sm);
      transition: background 0.15s, border-color 0.15s;
    }

    .new-chat-btn:hover {
      background: var(--bg-muted);
      border-color: var(--border-strong);
    }

    .sidebar-section-label {
      padding: 6px 14px 4px;
      font-size: 11px;
      font-weight: 600;
      color: var(--text-muted);
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }

    .history-list {
      flex: 1;
      overflow-y: auto;
      padding: 4px 8px 14px;
      display: flex;
      flex-direction: column;
      gap: 2px;
    }

    .history-empty {
      padding: 14px 10px;
      font-size: 12.5px;
      color: var(--text-muted);
    }

    .history-item {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
      padding: 8px 10px;
      border-radius: 8px;
      cursor: pointer;
      color: var(--text-secondary);
      font-size: 13px;
      transition: background 0.12s, color 0.12s;
      border: 1px solid transparent;
    }

    .history-item:hover {
      background: var(--bg-muted);
      color: var(--text-main);
    }

    .history-item.active {
      background: #ffffff;
      border-color: var(--border);
      color: var(--text-main);
      font-weight: 500;
      box-shadow: var(--shadow-sm);
    }

    .history-item-title {
      flex: 1;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .history-del-btn {
      opacity: 0;
      border: none;
      background: transparent;
      color: var(--text-muted);
      cursor: pointer;
      font-size: 13px;
      padding: 2px 4px;
      border-radius: 4px;
      line-height: 1;
      transition: opacity 0.12s, color 0.12s, background 0.12s;
    }

    .history-item:hover .history-del-btn {
      opacity: 1;
    }

    .history-del-btn:hover {
      color: var(--red);
      background: var(--red-soft);
    }

    /* Main Right Workspace */
    .main-area {
      flex: 1;
      min-width: 0;
      display: flex;
      flex-direction: column;
      height: 100vh;
      background: var(--bg-page);
    }

    .topbar {
      height: 52px;
      flex-shrink: 0;
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0 18px;
      background: rgba(255, 255, 255, 0.96);
      position: relative;
      z-index: 35;
    }

    .topbar-left {
      display: flex;
      align-items: center;
      gap: 10px;
    }

    /* Upper-Right Model / Provider Selector */
    .model-switcher {
      position: relative;
      display: inline-flex;
      align-items: center;
    }

    .model-picker-btn {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      height: 32px;
      padding: 0 11px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: #ffffff;
      color: var(--text-main);
      font-size: 12.5px;
      font-weight: 500;
      cursor: pointer;
      box-shadow: var(--shadow-sm);
      transition: background 0.15s, border-color 0.15s;
      max-width: 280px;
    }

    .model-picker-btn:hover {
      background: var(--bg-subtle);
      border-color: var(--border-strong);
    }

    .model-status-dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
      flex-shrink: 0;
      background: var(--emerald);
    }

    .model-status-dot.warn { background: var(--amber); }
    .model-status-dot.offline { background: var(--red); }

    .model-picker-label {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .model-picker-caret {
      font-size: 10px;
      color: var(--text-muted);
      flex-shrink: 0;
    }

    .model-popover {
      display: none;
      position: absolute;
      top: calc(100% + 8px);
      right: 0;
      width: 330px;
      max-width: calc(100vw - 24px);
      background: #ffffff;
      border: 1px solid var(--border);
      border-radius: 12px;
      box-shadow: var(--shadow-md);
      padding: 10px;
      z-index: 60;
    }

    .model-popover.open { display: block; }

    .model-popover-head {
      font-size: 11px;
      font-weight: 600;
      color: var(--text-muted);
      text-transform: uppercase;
      letter-spacing: 0.04em;
      padding: 2px 6px 8px;
    }

    .model-options-list {
      display: flex;
      flex-direction: column;
      gap: 3px;
      max-height: 245px;
      overflow-y: auto;
    }

    .model-option {
      width: 100%;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      padding: 7px 9px;
      border-radius: 8px;
      border: 1px solid transparent;
      background: transparent;
      text-align: left;
      cursor: pointer;
      color: var(--text-main);
      transition: background 0.12s, border-color 0.12s;
    }

    .model-option:hover {
      background: var(--bg-subtle);
    }

    .model-option.active {
      background: var(--accent-soft);
      border-color: var(--accent-border);
    }

    .model-option-main {
      min-width: 0;
      display: flex;
      flex-direction: column;
      gap: 1px;
    }

    .model-option-name {
      font-size: 12.5px;
      font-weight: 600;
      color: var(--text-main);
    }

    .model-option-sub {
      font-size: 11px;
      font-family: 'Fira Code', monospace;
      color: var(--text-muted);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .model-option-badge {
      flex-shrink: 0;
      font-size: 10px;
      font-weight: 600;
      padding: 2px 7px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--bg-muted);
      color: var(--text-secondary);
    }

    .model-option-badge.ready {
      background: var(--emerald-soft);
      border-color: var(--emerald-border);
      color: var(--emerald);
    }

    .model-option-badge.needs-key {
      background: var(--amber-soft);
      border-color: var(--amber-border);
      color: var(--amber);
    }

    .model-option-badge.unavailable {
      background: var(--red-soft);
      border-color: var(--red-border);
      color: var(--red);
    }

    .provider-config-box {
      margin-top: 9px;
      padding-top: 9px;
      border-top: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      gap: 8px;
    }

    .provider-msg {
      font-size: 12px;
      line-height: 1.45;
      padding: 8px 10px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--bg-subtle);
      color: var(--text-secondary);
    }

    .provider-msg.ready {
      background: var(--emerald-soft);
      border-color: var(--emerald-border);
      color: #065f46;
    }

    .provider-msg.needs-key {
      background: var(--amber-soft);
      border-color: var(--amber-border);
      color: #92400e;
    }

    .provider-msg.unavailable {
      background: var(--red-soft);
      border-color: var(--red-border);
      color: #991b1b;
    }

    .provider-key-wrap {
      display: none;
      flex-direction: column;
      gap: 6px;
    }

    .provider-key-wrap.visible { display: flex; }

    .provider-key-input {
      width: 100%;
      height: 34px;
      padding: 0 10px;
      border-radius: 8px;
      border: 1px solid var(--border-strong);
      font-family: 'Fira Code', monospace;
      font-size: 12px;
      color: var(--text-main);
      background: #ffffff;
      outline: none;
    }

    .provider-key-input:focus {
      border-color: var(--accent);
      box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.12);
    }

    .provider-key-actions {
      display: flex;
      align-items: center;
      justify-content: flex-end;
      gap: 6px;
    }

    /* Centered Chat Thread */
    .chat-viewport {
      flex: 1;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 12px 18px 12px;
    }

    .chat-column {
      width: 100%;
      max-width: 800px;
      min-width: 0;
      display: flex;
      flex-direction: column;
      flex: 1;
    }

    .welcome-spacer {
      flex: 1;
      display: flex;
      flex-direction: column;
      justify-content: flex-end;
      padding-bottom: 24px;
      min-height: 140px;
    }

    .welcome-spacer.hidden { display: none; }

    .welcome-hero { text-align: center; }

    .welcome-hero h1 {
      font-size: 30px;
      font-weight: 600;
      letter-spacing: -0.03em;
      color: var(--text-main);
    }

    /* 4 Practical Examples Directly Above Lower-Middle Search Bar */
    .quick-prompts-section {
      width: 100%;
      max-width: 800px;
      margin: 0 auto 12px;
    }

    .quick-prompts-section.hidden { display: none; }

    .quick-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 8px;
    }

    .quick-card {
      text-align: left;
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 12px 14px;
      cursor: pointer;
      font-family: inherit;
      font-size: 13px;
      font-weight: 500;
      line-height: 1.45;
      color: var(--text-main);
      transition: border-color 0.15s, background 0.15s, transform 0.1s;
    }

    .quick-card:hover {
      border-color: var(--border-strong);
      background: var(--bg-muted);
      transform: translateY(-1px);
    }

    /* Lower-Middle Centered Search Bar + Upload */
    .composer-dock {
      flex-shrink: 0;
      width: 100%;
      padding: 4px 18px 20px;
      background: linear-gradient(to top, #ffffff 82%, rgba(255, 255, 255, 0));
      display: flex;
      flex-direction: column;
      align-items: center;
      transition: padding-bottom 0.2s ease;
    }

    .composer-dock.welcome-mode { padding-bottom: 10vh; }

    .composer-box {
      width: 100%;
      max-width: 800px;
      background: #ffffff;
      border: 1px solid var(--border-strong);
      border-radius: 16px;
      padding: 11px 12px 10px 14px;
      box-shadow: var(--shadow-md);
      transition: border-color 0.15s, box-shadow 0.15s;
    }

    .composer-box:focus-within {
      border-color: var(--accent);
      box-shadow: 0 6px 24px rgba(37, 99, 235, 0.1);
    }

    .upload-banner {
      display: none;
      align-items: center;
      gap: 8px;
      font-size: 12px;
      padding: 5px 10px;
      margin-bottom: 8px;
      border-radius: 8px;
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      color: var(--text-secondary);
    }

    .upload-banner.visible { display: inline-flex; }
    .upload-banner.success { background: var(--emerald-soft); border-color: var(--emerald-border); color: #065f46; }
    .upload-banner.error { background: var(--red-soft); border-color: var(--red-border); color: var(--red); }

    .provider-alert-banner {
      display: none;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      font-size: 12px;
      line-height: 1.4;
      padding: 7px 10px;
      margin-bottom: 8px;
      border-radius: 8px;
      background: var(--amber-soft);
      border: 1px solid var(--amber-border);
      color: #92400e;
    }

    .provider-alert-banner.visible { display: flex; }
    .provider-alert-banner.unavailable {
      background: var(--red-soft);
      border-color: var(--red-border);
      color: #991b1b;
    }
    .provider-alert-action {
      flex-shrink: 0;
      font-size: 11.5px;
      font-weight: 600;
      padding: 3px 8px;
      border-radius: 6px;
      border: 1px solid currentColor;
      background: rgba(255, 255, 255, 0.75);
      color: inherit;
      cursor: pointer;
    }

    .composer-textarea {
      width: 100%;
      border: none;
      outline: none;
      resize: none;
      background: transparent;
      font-family: inherit;
      font-size: 14.5px;
      line-height: 1.5;
      color: var(--text-main);
      min-height: 26px;
      max-height: 150px;
    }

    .composer-textarea::placeholder { color: #94a3b8; }

    .composer-toolbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-top: 8px;
    }

    .upload-trigger {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      height: 32px;
      padding: 0 10px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: #ffffff;
      color: var(--text-secondary);
      font-size: 12.5px;
      font-weight: 500;
      cursor: pointer;
      transition: background 0.15s, color 0.15s, border-color 0.15s;
    }

    .upload-trigger:hover {
      background: var(--bg-subtle);
      color: var(--text-main);
      border-color: var(--border-strong);
    }

    .send-btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 34px;
      height: 34px;
      border-radius: 9px;
      border: none;
      background: #0f172a;
      color: #ffffff;
      font-size: 16px;
      font-weight: 600;
      cursor: pointer;
      transition: background 0.15s, opacity 0.15s;
    }

    .send-btn:hover:not(:disabled) { background: #1e293b; }
    .send-btn:disabled { opacity: 0.4; cursor: not-allowed; }

    /* Conversation Turn Cards */
    .messages-list {
      display: flex;
      flex-direction: column;
      gap: 24px;
      padding-bottom: 18px;
      min-width: 0;
    }

    .turn-group { display: flex; flex-direction: column; gap: 14px; min-width: 0; }
    .user-bubble-wrap { display: flex; justify-content: flex-end; }

    .user-bubble {
      max-width: 78%;
      background: var(--bg-muted);
      color: var(--text-main);
      border: 1px solid var(--border);
      padding: 10px 15px;
      border-radius: 16px 16px 4px 16px;
      font-size: 14.5px;
      line-height: 1.5;
      white-space: pre-wrap;
    }

    .exec-card {
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      border-radius: 14px;
      overflow: hidden;
      box-shadow: var(--shadow-sm);
      min-width: 0;
      max-width: 100%;
    }

    .exec-header {
      padding: 10px 14px;
      background: #ffffff;
      border-bottom: 1px solid var(--border);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }

    .exec-status-group {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 13px;
      font-weight: 600;
      color: var(--text-main);
    }

    .exec-meta-badges { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }

    .meta-badge {
      font-size: 11px;
      font-weight: 600;
      padding: 3px 8px;
      border-radius: 999px;
      background: var(--bg-muted);
      border: 1px solid var(--border);
      color: var(--text-secondary);
      font-family: 'Fira Code', monospace;
    }

    .sector-direct { background: var(--accent-soft); color: var(--accent); border-color: var(--accent-border); }
    .sector-web    { background: #eef2ff; color: #4338ca; border-color: #c7d2fe; }
    .sector-doc    { background: var(--emerald-soft); color: var(--emerald); border-color: var(--emerald-border); }
    .sector-hybrid { background: var(--violet-soft); color: var(--violet); border-color: var(--violet-border); }

    .pulse-ring {
      width: 9px;
      height: 9px;
      border-radius: 50%;
      background: var(--accent);
      display: inline-block;
      animation: pulse-dot 1.2s ease-in-out infinite;
    }

    .pulse-ring.done { background: var(--emerald); animation: none; }
    .pulse-ring.waiting { background: var(--amber); }
    .pulse-ring.error { background: var(--red); animation: none; }

    @keyframes pulse-dot {
      0%, 100% { transform: scale(0.95); opacity: 1; }
      50% { transform: scale(1.25); opacity: 0.48; }
    }

    .diagram-wrap {
      padding: 12px 14px 10px;
      background: #ffffff;
      border-bottom: 1px solid var(--border);
      overflow-x: auto;
    }

    .diagram-svg { width: 100%; min-width: 640px; height: auto; display: block; }

    .diagram-legend {
      display: flex;
      align-items: center;
      gap: 14px;
      margin-top: 8px;
      font-size: 11px;
      color: var(--text-muted);
      flex-wrap: wrap;
    }

    .legend-item { display: inline-flex; align-items: center; gap: 5px; }

    .legend-swatch {
      width: 9px;
      height: 9px;
      border-radius: 3px;
      border: 1px solid #cbd5e1;
      background: #ffffff;
    }

    .legend-swatch.active { background: #eff6ff; border-color: #2563eb; }
    .legend-swatch.done { background: #ecfdf5; border-color: #059669; }
    .legend-swatch.waiting { background: #fffbeb; border-color: #d97706; }

    .hitl-panel {
      margin: 12px 14px;
      padding: 14px 16px;
      border-radius: 12px;
      background: var(--amber-soft);
      border: 1px solid var(--amber-border);
      display: none;
    }

    .hitl-panel.visible { display: block; }

    .hitl-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 8px;
    }

    .hitl-title { font-size: 13.5px; font-weight: 600; color: #92400e; }
    .hitl-sub { font-size: 12px; color: #78350f; margin-bottom: 10px; }
    .hitl-queries-list { display: flex; flex-direction: column; gap: 6px; margin-bottom: 12px; }

    .hitl-query-input {
      width: 100%;
      padding: 7px 10px;
      border-radius: 8px;
      border: 1px solid #fcd34d;
      background: #ffffff;
      color: var(--text-main);
      font-family: 'Fira Code', monospace;
      font-size: 12px;
      outline: none;
    }

    .hitl-query-input:focus { border-color: var(--amber); }
    .hitl-actions { display: flex; flex-wrap: wrap; gap: 8px; }

    .btn-hitl {
      height: 32px;
      padding: 0 12px;
      border-radius: 8px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      border: 1px solid transparent;
    }

    .btn-hitl:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-approve { background: var(--emerald); color: #ffffff; }
    .btn-approve:hover:not(:disabled) { background: #047857; }
    .btn-edit { background: #ffffff; border-color: #f59e0b; color: #92400e; }
    .btn-edit:hover:not(:disabled) { background: #fef3c7; }
    .btn-cancel { background: #ffffff; border-color: #cbd5e1; color: var(--text-secondary); }
    .btn-cancel:hover:not(:disabled) { background: #f1f5f9; }

    .trace-tabs {
      display: flex;
      align-items: center;
      gap: 4px;
      padding: 8px 14px 0;
      border-bottom: 1px solid var(--border);
      background: var(--bg-subtle);
    }

    .trace-tab {
      padding: 7px 12px;
      font-size: 12px;
      font-weight: 600;
      color: var(--text-muted);
      background: transparent;
      border: none;
      border-bottom: 2px solid transparent;
      cursor: pointer;
    }

    .trace-tab.active { color: var(--text-main); border-bottom-color: var(--accent); }

    .trace-body { padding: 12px 14px; max-height: 290px; overflow-y: auto; }
    .steps-timeline { display: flex; flex-direction: column; gap: 8px; }

    .step-row {
      background: #ffffff;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 9px 12px;
      display: flex;
      flex-direction: column;
      gap: 5px;
      min-width: 0;
      max-width: 100%;
    }

    .step-row.running { border-color: var(--accent-border); background: var(--accent-soft); }
    .step-row-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; min-width: 0; }
    .step-row-title { font-size: 12.5px; font-weight: 600; color: var(--text-main); }
    .step-row-tag { font-size: 11px; font-family: 'Fira Code', monospace; color: var(--text-muted); flex-shrink: 0; }
    .step-row-detail {
      font-size: 12px;
      color: var(--text-secondary);
      line-height: 1.45;
      min-width: 0;
      overflow-wrap: anywhere;
      word-break: break-word;
    }
    .step-chips {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-top: 5px;
      min-width: 0;
      max-width: 100%;
    }

    .subquery-chip {
      display: inline-block;
      font-family: 'Fira Code', monospace;
      font-size: 11px;
      line-height: 1.4;
      padding: 3px 8px;
      border-radius: 6px;
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      color: var(--text-main);
      max-width: 100%;
      min-width: 0;
      white-space: normal;
      overflow-wrap: anywhere;
      word-break: break-word;
    }

    .terminal-box {
      display: none;
      background: #0f172a;
      color: #e2e8f0;
      border-radius: 8px;
      padding: 10px 12px;
      font-family: 'Fira Code', monospace;
      font-size: 11.5px;
      line-height: 1.55;
      white-space: pre-wrap;
      word-break: break-word;
    }

    .terminal-box.active { display: block; }

    .final-answer-card {
      background: #ffffff;
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 18px 20px;
      display: none;
      min-width: 0;
      max-width: 100%;
    }

    .final-answer-card.visible { display: block; }

    .final-answer-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding-bottom: 10px;
      margin-bottom: 12px;
      border-bottom: 1px solid var(--bg-muted);
    }

    .final-answer-label { font-size: 12px; font-weight: 600; color: var(--emerald); }
    .final-actions { display: flex; gap: 6px; }

    .mini-btn {
      font-size: 11.5px;
      font-weight: 500;
      padding: 4px 9px;
      border-radius: 6px;
      border: 1px solid var(--border);
      background: #ffffff;
      color: var(--text-secondary);
      cursor: pointer;
    }

    .mini-btn:hover { background: var(--bg-subtle); color: var(--text-main); }

    .markdown-body { font-size: 14.5px; line-height: 1.68; color: var(--text-main); }
    .markdown-body h1 { font-size: 19px; font-weight: 700; margin: 14px 0 8px; }
    .markdown-body h2 { font-size: 16.5px; font-weight: 600; margin: 14px 0 6px; }
    .markdown-body h3 { font-size: 14.5px; font-weight: 600; margin: 10px 0 5px; }
    .markdown-body p { margin-bottom: 10px; }
    .markdown-body ul, .markdown-body ol { padding-left: 20px; margin-bottom: 10px; }
    .markdown-body li { margin-bottom: 4px; }
    .markdown-body table { border-collapse: collapse; width: 100%; margin: 10px 0; font-size: 13px; }
    .markdown-body th, .markdown-body td { border: 1px solid var(--border); padding: 7px 10px; text-align: left; }
    .markdown-body th { background: var(--bg-subtle); font-weight: 600; }
    .markdown-body code {
      font-family: 'Fira Code', monospace;
      font-size: 12.5px;
      background: var(--bg-muted);
      padding: 2px 5px;
      border-radius: 4px;
    }
    .markdown-body pre {
      background: #f8fafc;
      border: 1px solid var(--border);
      padding: 11px 13px;
      border-radius: 8px;
      overflow-x: auto;
      margin-bottom: 12px;
    }
    .markdown-body a { color: var(--accent); text-decoration: underline; }
    .markdown-body blockquote {
      border-left: 3px solid var(--border-strong);
      padding-left: 12px;
      color: var(--text-secondary);
      margin-bottom: 10px;
    }

    .sources-strip {
      margin-top: 14px;
      padding-top: 12px;
      border-top: 1px solid var(--bg-muted);
      min-width: 0;
      max-width: 100%;
    }
    .sources-strip-title {
      font-size: 11.5px;
      font-weight: 600;
      color: var(--text-muted);
      margin-bottom: 7px;
      text-transform: uppercase;
      letter-spacing: 0.03em;
    }
    .sources-chips {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      min-width: 0;
      max-width: 100%;
    }
    .source-chip {
      display: inline-flex;
      align-items: flex-start;
      gap: 6px;
      font-size: 11.5px;
      line-height: 1.38;
      padding: 5px 9px;
      border-radius: 8px;
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      color: var(--text-secondary);
      text-decoration: none;
      max-width: 100%;
      min-width: 0;
      white-space: normal;
      overflow-wrap: anywhere;
      word-break: break-word;
      transition: border-color 0.15s, background 0.15s, color 0.15s;
    }
    .source-chip:hover {
      border-color: var(--border-strong);
      background: var(--bg-muted);
      color: var(--text-main);
    }
    .source-prefix {
      flex-shrink: 0;
      font-family: 'Fira Code', monospace;
      font-size: 10px;
      font-weight: 600;
      padding: 1px 5px;
      border-radius: 4px;
      background: #ffffff;
      border: 1px solid var(--border);
      color: var(--text-main);
      margin-top: 1px;
    }

    .error-banner {
      display: none;
      margin: 12px 14px;
      padding: 10px 12px;
      border-radius: 10px;
      background: var(--red-soft);
      border: 1px solid var(--red-border);
      color: var(--red);
      font-size: 12.5px;
      line-height: 1.45;
    }

    .error-banner.visible { display: block; }

    @media (max-width: 780px) {
      .sidebar {
        position: fixed;
        top: 0;
        left: 0;
        bottom: 0;
        box-shadow: var(--shadow-md);
      }
      .quick-grid { grid-template-columns: 1fr; }
      .user-bubble { max-width: 92%; }
    }
  </style>
</head>
<body>
  <div class="app-layout">
    <!-- Left Chat History Sidebar -->
    <aside class="sidebar" id="sidebar">
      <div class="sidebar-header">
        <a href="/" class="brand">
          <div class="brand-mark">N</div>
          <span class="brand-title">Nexus AI</span>
        </a>
        <button type="button" class="icon-btn" title="Collapse sidebar" onclick="toggleSidebar()">&#9776;</button>
      </div>

      <div class="sidebar-new-wrap">
        <button type="button" class="new-chat-btn" onclick="startNewChat()">
          <span>+</span>
          <span>New chat</span>
        </button>
      </div>

      <div class="sidebar-section-label">Chat History</div>
      <div class="history-list" id="history-list">
        <div class="history-empty">No saved conversations yet</div>
      </div>
    </aside>

    <!-- Main Chat & Workflow Canvas -->
    <div class="main-area">
      <header class="topbar">
        <div class="topbar-left">
          <button type="button" class="icon-btn" id="open-sidebar-btn" title="Toggle chat history" onclick="toggleSidebar()" style="display:none;">&#9776;</button>
        </div>

        <div class="model-switcher" id="model-switcher">
          <button
            type="button"
            class="model-picker-btn"
            id="model-picker-btn"
            aria-expanded="false"
            onclick="toggleModelPopover(event)"
          >
            <span class="model-status-dot" id="model-picker-dot"></span>
            <span class="model-picker-label" id="model-picker-label">NVIDIA · nemotron-3-ultra-550b</span>
            <span class="model-picker-caret">&#9662;</span>
          </button>

          <div class="model-popover" id="model-popover">
            <div class="model-popover-head">Select Model Provider</div>
            <div class="model-options-list" id="provider-options-list"></div>

            <div class="provider-config-box" id="provider-config-box">
              <div class="provider-msg ready" id="provider-config-msg"></div>
              <div class="provider-key-wrap" id="provider-key-wrap">
                <input
                  type="password"
                  id="provider-api-key-input"
                  class="provider-key-input"
                  placeholder="Paste API key..."
                  autocomplete="off"
                />
                <div class="provider-key-actions">
                  <button type="button" class="mini-btn" onclick="clearProviderKey()">Clear</button>
                  <button type="button" class="mini-btn" onclick="applyProviderKey()">Apply Key</button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </header>

      <main class="chat-viewport" id="chat-viewport">
        <div class="chat-column">
          <div class="welcome-spacer" id="welcome-spacer">
            <div class="welcome-hero">
              <h1>What are we exploring today?</h1>
            </div>
          </div>
          <div class="messages-list" id="messages-list"></div>
        </div>
      </main>

      <!-- Lower-Middle 4 Practical Examples Directly Above Search Bar -->
      <section class="composer-dock welcome-mode" id="composer-dock">
        <div class="quick-prompts-section" id="quick-prompts-section">
          <div class="quick-grid">
            <button type="button" class="quick-card" onclick="runQuickPrompt(0)">
              Design a thread-safe token bucket rate limiter in Python and explain its time complexity
            </button>
            <button type="button" class="quick-card" onclick="runQuickPrompt(1)">
              What are the latest 2026 breakthroughs in solid-state EV batteries?
            </button>
            <button type="button" class="quick-card" onclick="runQuickPrompt(2)">
              Summarize Nexus AI's architecture specifications and RAG evaluation metrics in the local repository files
            </button>
            <button type="button" class="quick-card" onclick="runQuickPrompt(3)">
              Compare the Nexus AI system specs in local data files with current 2026 agentic RAG frameworks online
            </button>
          </div>
        </div>

        <div class="composer-box">
          <div class="provider-alert-banner" id="provider-alert-banner">
            <span id="provider-alert-text"></span>
            <button type="button" class="provider-alert-action" onclick="openModelPopover(true)">Configure Model</button>
          </div>

          <div class="upload-banner" id="upload-banner">
            <span id="upload-banner-text"></span>
          </div>

          <textarea
            id="query-input"
            class="composer-textarea"
            rows="1"
            placeholder="Ask anything..."
          ></textarea>

          <div class="composer-toolbar">
            <div>
              <input
                type="file"
                id="file-upload"
                style="display: none;"
                accept=".pdf,.txt,.md,.csv"
                onchange="handleFileUpload(event)"
              />
              <button type="button" class="upload-trigger" onclick="document.getElementById('file-upload').click()">
                <span>+ Upload document</span>
              </button>
            </div>

            <button type="button" class="send-btn" id="send-btn" title="Send" onclick="submitComposer()">
              &#8593;
            </button>
          </div>
        </div>
      </section>
    </div>
  </div>

  <script>
    const QUICK_PROMPTS = [
      "Design a thread-safe token bucket rate limiter in Python and explain its time complexity",
      "What are the latest 2026 breakthroughs in solid-state EV batteries?",
      "Summarize Nexus AI's architecture specifications and RAG evaluation metrics in the local repository files",
      "Compare the Nexus AI system specs in local data files with current 2026 agentic RAG frameworks online"
    ];

    function getOrCreateClientId() {
      const storageKey = "nexus_client_id";
      try {
        let cid = localStorage.getItem(storageKey);
        if (!cid) {
          const rand = (window.crypto && crypto.randomUUID)
            ? crypto.randomUUID()
            : (Math.random().toString(36).slice(2) + Date.now().toString(36));
          cid = "usr_" + rand.replace(/[^a-zA-Z0-9_-]/g, "");
          localStorage.setItem(storageKey, cid);
        }
        return cid;
      } catch (_) {
        if (!window.__nexusClientIdFallback) {
          window.__nexusClientIdFallback = "usr_" + Math.random().toString(36).slice(2);
        }
        return window.__nexusClientIdFallback;
      }
    }

    const clientId = getOrCreateClientId();
    function apiHeaders(extra = {}) {
      return { "X-Client-Id": clientId, ...extra };
    }

    let threadId = "web_chat_" + Math.random().toString(36).slice(2, 9);
    let activeTurn = null;
    const turnStore = {};
    let isBusy = false;

    let providersCatalog = [
      {
        id: "nvidia",
        name: "NVIDIA NIM",
        model: "nvidia/nemotron-3-ultra-550b-a55b",
        requires_user_key: false,
        has_server_key: true,
        cloud_available: true,
        status_message: "Connected via pre-configured NVIDIA key"
      },
      {
        id: "google",
        name: "Google Gemini",
        model: "gemini-2.5-flash",
        requires_user_key: true,
        has_server_key: false,
        cloud_available: true,
        status_message: "Please enter your Google Gemini API key"
      },
      {
        id: "openai",
        name: "OpenAI",
        model: "gpt-4o-mini",
        requires_user_key: true,
        has_server_key: false,
        cloud_available: true,
        status_message: "Please enter your OpenAI API key"
      },
      {
        id: "anthropic",
        name: "Anthropic Claude",
        model: "claude-3-5-sonnet-latest",
        requires_user_key: true,
        has_server_key: false,
        cloud_available: true,
        status_message: "Please enter your Anthropic API key"
      },
      {
        id: "groq",
        name: "Groq",
        model: "llama-3.3-70b-versatile",
        requires_user_key: true,
        has_server_key: false,
        cloud_available: true,
        status_message: "Please enter your Groq API key"
      },
      {
        id: "openrouter",
        name: "OpenRouter",
        model: "meta-llama/llama-3.3-70b-instruct",
        requires_user_key: true,
        has_server_key: false,
        cloud_available: true,
        status_message: "Please enter your OpenRouter API key"
      },
      {
        id: "ollama",
        name: "Ollama (Local)",
        model: "llama3.2:1b / qwen3:4b",
        requires_user_key: false,
        has_server_key: false,
        cloud_available: false,
        status_message: "Local LLM is right now unavailable in the cloud, but with some time it will be available."
      }
    ];
    let selectedProviderId = "nvidia";
    const sessionApiKeys = {};

    const sidebarEl = document.getElementById("sidebar");
    const openSidebarBtn = document.getElementById("open-sidebar-btn");
    const historyListEl = document.getElementById("history-list");
    const queryInput = document.getElementById("query-input");
    const messagesList = document.getElementById("messages-list");
    const chatViewport = document.getElementById("chat-viewport");
    const welcomeSpacer = document.getElementById("welcome-spacer");
    const quickSection = document.getElementById("quick-prompts-section");
    const composerDock = document.getElementById("composer-dock");
    const sendBtn = document.getElementById("send-btn");
    const modelSwitcherEl = document.getElementById("model-switcher");
    const modelPickerBtnEl = document.getElementById("model-picker-btn");
    const modelPopoverEl = document.getElementById("model-popover");
    const modelPickerDotEl = document.getElementById("model-picker-dot");
    const modelPickerLabelEl = document.getElementById("model-picker-label");
    const providerOptionsListEl = document.getElementById("provider-options-list");
    const providerConfigMsgEl = document.getElementById("provider-config-msg");
    const providerKeyWrapEl = document.getElementById("provider-key-wrap");
    const providerApiKeyInputEl = document.getElementById("provider-api-key-input");
    const providerAlertBannerEl = document.getElementById("provider-alert-banner");
    const providerAlertTextEl = document.getElementById("provider-alert-text");

    providerApiKeyInputEl.addEventListener("input", () => {
      const val = providerApiKeyInputEl.value.trim();
      if (val) {
        sessionApiKeys[selectedProviderId] = val;
      } else {
        delete sessionApiKeys[selectedProviderId];
      }
      renderProviderControls();
    });

    providerApiKeyInputEl.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        applyProviderKey();
      }
    });

    document.addEventListener("click", (e) => {
      if (modelPopoverEl.classList.contains("open") && !modelSwitcherEl.contains(e.target)) {
        const isAlertBtn = e.target.closest && e.target.closest(".provider-alert-action");
        if (!isAlertBtn) {
          closeModelPopover();
        }
      }
    });

    function getProviderObj(id = selectedProviderId) {
      return providersCatalog.find(p => p.id === id) || providersCatalog[0];
    }

    function getProviderReadiness(p) {
      if (!p.cloud_available) {
        return {
          ready: false,
          state: "unavailable",
          badge: "Unavailable",
          message: "Local LLM (Ollama) is right now unavailable in the cloud, but with some time it will be available."
        };
      }
      if (!p.requires_user_key && p.has_server_key) {
        return {
          ready: true,
          state: "ready",
          badge: "Ready",
          message: `${p.name} (${p.model}) is connected with the pre-configured server key and ready.`
        };
      }
      const userKey = (sessionApiKeys[p.id] || "").trim();
      if (userKey) {
        return {
          ready: true,
          state: "ready",
          badge: "Key Ready",
          message: `${p.name} API key is set for this session. Ready to run.`
        };
      }
      return {
        ready: false,
        state: "needs-key",
        badge: "API Key",
        message: `Please enter your ${p.name} API key to use this model.`
      };
    }

    function renderProviderControls() {
      const active = getProviderObj();
      const activeState = getProviderReadiness(active);

      modelPickerDotEl.className = "model-status-dot" + (
        activeState.state === "unavailable" ? " offline" : (activeState.state === "needs-key" ? " warn" : "")
      );
      const shortModel = (active.model || "").split("/").pop();
      if (active.id === "ollama") {
        modelPickerLabelEl.textContent = "Ollama · Unavailable";
      } else {
        modelPickerLabelEl.textContent = `${active.name.replace(" NIM", "")} · ${shortModel}`;
      }

      providerOptionsListEl.innerHTML = providersCatalog.map(p => {
        const r = getProviderReadiness(p);
        const activeCls = p.id === selectedProviderId ? " active" : "";
        return `
          <button type="button" class="model-option${activeCls}" onclick="selectProvider('${escapeHtml(p.id)}')">
            <div class="model-option-main">
              <div class="model-option-name">${escapeHtml(p.name)}</div>
              <div class="model-option-sub">${escapeHtml(p.model)}</div>
            </div>
            <span class="model-option-badge ${r.state}">${escapeHtml(r.badge)}</span>
          </button>
        `;
      }).join("");

      providerConfigMsgEl.className = `provider-msg ${activeState.state}`;
      providerConfigMsgEl.textContent = activeState.message;

      const showKeyBox = active.cloud_available && (active.requires_user_key || !active.has_server_key);
      providerKeyWrapEl.classList.toggle("visible", showKeyBox);
      if (showKeyBox) {
        providerApiKeyInputEl.placeholder = `Enter your ${active.name} API key...`;
        const stored = sessionApiKeys[active.id] || "";
        if (providerApiKeyInputEl.value !== stored) {
          providerApiKeyInputEl.value = stored;
        }
      } else {
        providerApiKeyInputEl.value = "";
      }

      if (activeState.ready) {
        providerAlertBannerEl.className = "provider-alert-banner";
      }
    }

    function openModelPopover(focusKey = false) {
      modelPopoverEl.classList.add("open");
      modelPickerBtnEl.setAttribute("aria-expanded", "true");
      renderProviderControls();
      if (focusKey && providerKeyWrapEl.classList.contains("visible")) {
        setTimeout(() => providerApiKeyInputEl.focus(), 20);
      }
    }

    function closeModelPopover() {
      modelPopoverEl.classList.remove("open");
      modelPickerBtnEl.setAttribute("aria-expanded", "false");
    }

    function toggleModelPopover(event) {
      if (event) event.stopPropagation();
      if (modelPopoverEl.classList.contains("open")) {
        closeModelPopover();
      } else {
        openModelPopover(true);
      }
    }

    function selectProvider(providerId) {
      selectedProviderId = providerId;
      renderProviderControls();
      const active = getProviderObj();
      const readiness = getProviderReadiness(active);
      if (!readiness.ready) {
        providerAlertTextEl.textContent = readiness.message;
        providerAlertBannerEl.className =
          "provider-alert-banner visible" + (readiness.state === "unavailable" ? " unavailable" : "");
      } else {
        providerAlertBannerEl.className = "provider-alert-banner";
      }
      if (providerKeyWrapEl.classList.contains("visible")) {
        setTimeout(() => providerApiKeyInputEl.focus(), 20);
      }
    }

    function applyProviderKey() {
      const val = providerApiKeyInputEl.value.trim();
      if (val) {
        sessionApiKeys[selectedProviderId] = val;
        providerAlertBannerEl.className = "provider-alert-banner";
        renderProviderControls();
        closeModelPopover();
      } else {
        delete sessionApiKeys[selectedProviderId];
        renderProviderControls();
        providerApiKeyInputEl.focus();
      }
    }

    function clearProviderKey() {
      delete sessionApiKeys[selectedProviderId];
      providerApiKeyInputEl.value = "";
      renderProviderControls();
      providerApiKeyInputEl.focus();
    }

    function ensureProviderReady() {
      const active = getProviderObj();
      const readiness = getProviderReadiness(active);
      if (!readiness.ready) {
        providerAlertTextEl.textContent = readiness.message;
        providerAlertBannerEl.className =
          "provider-alert-banner visible" + (readiness.state === "unavailable" ? " unavailable" : "");
        openModelPopover(true);
        return { ok: false };
      }
      providerAlertBannerEl.className = "provider-alert-banner";
      return {
        ok: true,
        provider: active.id,
        model: active.model,
        api_key: (sessionApiKeys[active.id] || "").trim() || null
      };
    }

    async function loadProviders() {
      try {
        const res = await fetch("/api/providers");
        if (!res.ok) return;
        const data = await res.json();
        if (Array.isArray(data.providers) && data.providers.length > 0) {
          providersCatalog = data.providers;
          if (!providersCatalog.some(p => p.id === selectedProviderId)) {
            selectedProviderId = data.default_provider || providersCatalog[0].id;
          }
          renderProviderControls();
        }
      } catch (_) {}
    }

    function formatSourceLabel(rawTitle) {
      let clean = String(rawTitle || "").trim();
      clean = clean.replace(/^results\s+for:\s*/i, "");
      if (!clean) return "Untitled source";
      return clean;
    }

    queryInput.addEventListener("input", () => {
      queryInput.style.height = "auto";
      queryInput.style.height = Math.min(queryInput.scrollHeight, 150) + "px";
    });

    queryInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        submitComposer();
      }
    });

    function toggleSidebar() {
      const collapsed = sidebarEl.classList.toggle("collapsed");
      openSidebarBtn.style.display = collapsed ? "inline-flex" : "none";
    }

    function escapeHtml(str) {
      return String(str ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
    }

    function renderSafeMarkdown(mdText) {
      const rawHtml = window.marked ? marked.parse(mdText || "") : escapeHtml(mdText || "");
      const doc = new DOMParser().parseFromString(rawHtml, "text/html");
      doc.querySelectorAll("script, iframe, object, embed, style").forEach(el => el.remove());
      doc.querySelectorAll("*").forEach(el => {
        for (const attr of Array.from(el.attributes)) {
          const name = attr.name.toLowerCase();
          const val = (attr.value || "").trim().toLowerCase();
          if (name.startsWith("on") || (name === "href" && val.startsWith("javascript:"))) {
            el.removeAttribute(attr.name);
          }
        }
      });
      return doc.body.innerHTML;
    }

    async function refreshChatHistory() {
      try {
        const res = await fetch("/api/threads", { headers: apiHeaders() });
        if (!res.ok) return;
        const data = await res.json();
        const threads = data.threads || [];
        if (threads.length === 0) {
          historyListEl.innerHTML = `<div class="history-empty">No saved conversations yet</div>`;
          return;
        }
        historyListEl.innerHTML = threads.map(t => {
          const isActive = t.thread_id === threadId ? " active" : "";
          return `
            <div class="history-item${isActive}" onclick="loadThread('${escapeHtml(t.thread_id)}')">
              <span class="history-item-title" title="${escapeHtml(t.title)}">${escapeHtml(t.title)}</span>
              <button type="button" class="history-del-btn" title="Delete chat" onclick="deleteChatThread(event, '${escapeHtml(t.thread_id)}')">&times;</button>
            </div>
          `;
        }).join("");
      } catch (_) {}
    }

    async function deleteChatThread(event, tid) {
      event.stopPropagation();
      if (isBusy) return;
      try {
        await fetch(`/api/threads/${encodeURIComponent(tid)}`, {
          method: "DELETE",
          headers: apiHeaders(),
        });
        if (tid === threadId) {
          startNewChat();
        } else {
          await refreshChatHistory();
        }
      } catch (_) {}
    }

    async function loadThread(tid) {
      if (isBusy) return;
      try {
        const res = await fetch(`/api/threads/${encodeURIComponent(tid)}`, {
          headers: apiHeaders(),
        });
        if (!res.ok) return;
        const data = await res.json();
        threadId = tid;
        messagesList.innerHTML = "";
        welcomeSpacer.classList.add("hidden");
        quickSection.classList.add("hidden");
        composerDock.classList.remove("welcome-mode");

        const turns = data.turns || [];
        for (const savedTurn of turns) {
          const turn = createTurnCard(savedTurn.query || "Query");
          activeTurn = turn;

          for (const line of (savedTurn.logs || [])) {
            handleStreamEvent(turn, { type: "log", line });
          }

          if (savedTurn.mode) {
            const upperMode = String(savedTurn.mode).toUpperCase();
            const targetMap = { DIRECT: "direct_responder", DOC: "rag_searcher", WEB: "planner", HYBRID: "planner" };
            handleStreamEvent(turn, { type: "route_decision", mode: upperMode, target: targetMap[upperMode] || "planner" });
          }

          for (const n of (savedTurn.nodes || [])) {
            if (n.node && n.node !== "route_query") {
              handleStreamEvent(turn, { type: "node_start", node: n.node });
              handleStreamEvent(turn, { type: "node_complete", node: n.node, output: n.output || {} });
            }
          }

          if (savedTurn.interrupt) {
            handleStreamEvent(turn, {
              type: "interrupt",
              thread_id: tid,
              query: savedTurn.interrupt.query || savedTurn.query,
              search_queries: savedTurn.interrupt.search_queries || [],
            });
          } else if (savedTurn.final_output) {
            handleStreamEvent(turn, { type: "final_output", ...savedTurn.final_output });
          } else if (savedTurn.error) {
            handleStreamEvent(turn, { type: "error", message: savedTurn.error });
          }
        }
        await refreshChatHistory();
      } catch (_) {}
    }

    function startNewChat() {
      if (isBusy) return;
      threadId = "web_chat_" + Math.random().toString(36).slice(2, 9);
      activeTurn = null;
      messagesList.innerHTML = "";
      welcomeSpacer.classList.remove("hidden");
      quickSection.classList.remove("hidden");
      composerDock.classList.add("welcome-mode");
      queryInput.value = "";
      queryInput.style.height = "auto";
      refreshChatHistory();
      queryInput.focus();
    }

    function runQuickPrompt(index) {
      const prompt = QUICK_PROMPTS[index];
      if (!prompt || isBusy) return;
      queryInput.value = prompt;
      submitComposer();
    }

    function svgNode(turnId, key, x, y, w, h, title, defaultSub) {
      const cx = x + w / 2;
      return `
        <g id="${turnId}-node-${key}">
          <rect class="n-rect" x="${x}" y="${y}" width="${w}" height="${h}" rx="8"
                fill="#ffffff" stroke="#cbd5e1" stroke-width="1.5" />
          <text class="n-title" x="${cx}" y="${y + 19}" text-anchor="middle"
                font-size="11" font-weight="600" fill="#0f172a">${escapeHtml(title)}</text>
          <text id="${turnId}-sub-${key}" x="${cx}" y="${y + 34}" text-anchor="middle"
                font-size="9.5" font-weight="500" fill="#64748b" font-family="Fira Code, monospace">${escapeHtml(defaultSub)}</text>
        </g>
      `;
    }

    function buildDiagramSvg(turnId) {
      return `
        <svg class="diagram-svg" viewBox="0 0 820 218" xmlns="http://www.w3.org/2000/svg">
          <defs>
            <marker id="arrow-${turnId}" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto">
              <path d="M0,0 L7,3.5 L0,7 z" fill="#94a3b8" />
            </marker>
            <marker id="arrow-active-${turnId}" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto">
              <path d="M0,0 L7,3.5 L0,7 z" fill="#2563eb" />
            </marker>
            <marker id="arrow-done-${turnId}" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto">
              <path d="M0,0 L7,3.5 L0,7 z" fill="#059669" />
            </marker>
          </defs>

          <g fill="none" stroke="#cbd5e1" stroke-width="1.6" marker-end="url(#arrow-${turnId})">
            <line id="${turnId}-edge-start" x1="56" y1="104" x2="78" y2="104" />
            <path id="${turnId}-edge-direct" d="M 134 80 L 134 34 L 288 34" />
            <path id="${turnId}-edge-direct-end" d="M 412 34 L 774 34 L 774 82" />
            <line id="${turnId}-edge-planner" x1="186" y1="104" x2="210" y2="104" />
            <path id="${turnId}-edge-doc" d="M 134 128 L 134 186 L 444 186" />
            <line id="${turnId}-edge-approval" x1="306" y1="104" x2="328" y2="104" />
            <line id="${turnId}-edge-searcher" x1="428" y1="104" x2="450" y2="104" />
            <path id="${turnId}-edge-cancel" d="M 380 128 L 380 144 L 720 144 L 720 130" stroke-dasharray="4 3" />
            <line id="${turnId}-edge-reflect" x1="546" y1="104" x2="572" y2="104" />
            <line id="${turnId}-edge-hybrid" x1="498" y1="128" x2="498" y2="156" />
            <path id="${turnId}-edge-rag-reflect" d="M 552 182 L 620 182 L 620 130" />
            <path id="${turnId}-edge-loop" d="M 622 80 L 622 64 L 500 64 L 500 78" stroke-dasharray="3 3" />
            <line id="${turnId}-edge-writer" x1="668" y1="104" x2="686" y2="104" />
            <line id="${turnId}-edge-writer-end" x1="752" y1="104" x2="764" y2="104" />
          </g>

          <text x="168" y="26" font-size="9.5" font-weight="600" fill="#64748b" font-family="Fira Code, monospace">DIRECT</text>
          <text x="275" y="198" font-size="9.5" font-weight="600" fill="#64748b" font-family="Fira Code, monospace">DOC</text>
          <text x="561" y="58" text-anchor="middle" font-size="9" font-weight="600" fill="#64748b" font-family="Fira Code, monospace">re-search (c&lt;2)</text>

          <circle cx="34" cy="104" r="20" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5" />
          <text x="34" y="107" text-anchor="middle" font-size="10" font-weight="600" fill="#475569">START</text>

          <circle cx="786" cy="104" r="20" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5" id="${turnId}-node-end-circle" />
          <text x="786" y="107" text-anchor="middle" font-size="10" font-weight="600" fill="#475569">END</text>

          ${svgNode(turnId, "route_query", 82, 80, 104, 48, "4-Way Router", "route_query")}
          ${svgNode(turnId, "direct_responder", 292, 12, 120, 44, "Direct Answer", "O(1) memory")}
          ${svgNode(turnId, "planner", 214, 80, 92, 48, "Planner", "sub-queries")}
          ${svgNode(turnId, "plan_approval", 332, 80, 96, 48, "Human Gate", "interrupt()")}
          ${svgNode(turnId, "searcher", 454, 80, 92, 48, "Web Search", "parallel Tavily")}
          ${svgNode(turnId, "rag_searcher", 448, 160, 104, 46, "Local RAG", "FAISS + Rank")}
          ${svgNode(turnId, "reflection", 576, 80, 92, 48, "Reflection", "audit c<2")}
          ${svgNode(turnId, "writer", 688, 80, 64, 48, "Writer", "synthesis")}
        </svg>
      `;
    }

    function setDiagramNodeState(turn, nodeKey, status, subText) {
      const g = document.getElementById(`${turn.id}-node-${nodeKey}`);
      const subEl = document.getElementById(`${turn.id}-sub-${nodeKey}`);
      if (!g) return;
      const rect = g.querySelector(".n-rect");
      if (status === "active") {
        rect.setAttribute("fill", "#eff6ff");
        rect.setAttribute("stroke", "#2563eb");
        rect.setAttribute("stroke-width", "2.2");
        if (subEl) subEl.setAttribute("fill", "#2563eb");
      } else if (status === "waiting") {
        rect.setAttribute("fill", "#fffbeb");
        rect.setAttribute("stroke", "#d97706");
        rect.setAttribute("stroke-width", "2.2");
        if (subEl) subEl.setAttribute("fill", "#b45309");
      } else if (status === "done") {
        rect.setAttribute("fill", "#ecfdf5");
        rect.setAttribute("stroke", "#059669");
        rect.setAttribute("stroke-width", "1.8");
        if (subEl) subEl.setAttribute("fill", "#047857");
      } else if (status === "dimmed") {
        rect.setAttribute("fill", "#f8fafc");
        rect.setAttribute("stroke", "#e2e8f0");
        rect.setAttribute("stroke-width", "1.2");
        g.style.opacity = "0.5";
      }
      if (subText && subEl) subEl.textContent = subText;
    }

    function highlightEdge(turn, edgeKey, mode = "done") {
      const edge = document.getElementById(`${turn.id}-edge-${edgeKey}`);
      if (!edge) return;
      const color = mode === "active" ? "#2563eb" : "#059669";
      const marker = mode === "active" ? `url(#arrow-active-${turn.id})` : `url(#arrow-done-${turn.id})`;
      edge.setAttribute("stroke", color);
      edge.setAttribute("stroke-width", "2.2");
      edge.setAttribute("marker-end", marker);
    }

    function createTurnCard(query) {
      const id = "turn_" + Date.now() + "_" + Math.random().toString(36).slice(2, 6);
      const wrap = document.createElement("div");
      wrap.className = "turn-group";
      wrap.innerHTML = `
        <div class="user-bubble-wrap">
          <div class="user-bubble">${escapeHtml(query)}</div>
        </div>

        <div class="exec-card" id="${id}-card">
          <div class="exec-header">
            <div class="exec-status-group">
              <span class="pulse-ring" id="${id}-dot"></span>
              <span id="${id}-status-text">Initializing graph execution...</span>
            </div>
            <div class="exec-meta-badges">
              <span class="meta-badge" id="${id}-sector-badge">Sector: Routing...</span>
              <span class="meta-badge" id="${id}-loop-badge">Loop: 0/2</span>
            </div>
          </div>

          <div class="diagram-wrap">
            ${buildDiagramSvg(id)}
            <div class="diagram-legend">
              <span class="legend-item"><span class="legend-swatch active"></span> Activated</span>
              <span class="legend-item"><span class="legend-swatch waiting"></span> Human Approval</span>
              <span class="legend-item"><span class="legend-swatch done"></span> Completed</span>
              <span class="legend-item"><span class="legend-swatch"></span> Not Triggered</span>
            </div>
          </div>

          <div class="hitl-panel" id="${id}-hitl">
            <div class="hitl-header">
              <div class="hitl-title">&#9208; Human-in-the-Loop Approval (plan_approval)</div>
              <span class="meta-badge">SQLite Checkpointed</span>
            </div>
            <div class="hitl-sub">
              Review or edit the proposed search sub-queries before resuming execution:
            </div>
            <div class="hitl-queries-list" id="${id}-hitl-queries"></div>
            <div class="hitl-actions">
              <button type="button" class="btn-hitl btn-approve" id="${id}-btn-approve" onclick="submitHitlDecision('${id}', 'approve')">Approve &amp; Search</button>
              <button type="button" class="btn-hitl btn-edit" id="${id}-btn-edit" onclick="submitHitlDecision('${id}', 'edit')">Run Edited Queries</button>
              <button type="button" class="btn-hitl btn-cancel" id="${id}-btn-cancel" onclick="submitHitlDecision('${id}', 'cancel')">Cancel Web Search</button>
            </div>
          </div>

          <div class="error-banner" id="${id}-error"></div>

          <div class="trace-tabs">
            <button type="button" class="trace-tab active" id="${id}-tab-steps" onclick="switchTraceTab('${id}', 'steps')">Step-by-Step Outputs</button>
            <button type="button" class="trace-tab" id="${id}-tab-logs" onclick="switchTraceTab('${id}', 'logs')">Terminal Stream (<span id="${id}-log-count">0</span>)</button>
          </div>

          <div class="trace-body">
            <div class="steps-timeline" id="${id}-steps"></div>
            <div class="terminal-box" id="${id}-logs"></div>
          </div>
        </div>

        <div class="final-answer-card" id="${id}-final">
          <div class="final-answer-head">
            <div class="final-answer-label" id="${id}-final-label">Final Output</div>
            <div class="final-actions">
              <button type="button" class="mini-btn" id="${id}-copy-btn" onclick="copyTurnMarkdown('${id}')">Copy</button>
              <button type="button" class="mini-btn" onclick="downloadTurnMarkdown('${id}')">Download .md</button>
            </div>
          </div>
          <div class="markdown-body" id="${id}-final-body"></div>
          <div class="sources-strip" id="${id}-sources-wrap" style="display:none;">
            <div class="sources-strip-title" id="${id}-sources-title">Sources</div>
            <div class="sources-chips" id="${id}-sources-chips"></div>
          </div>
        </div>
      `;

      messagesList.appendChild(wrap);
      chatViewport.scrollTop = chatViewport.scrollHeight;

      const turnObj = { id, query, markdown: "", logCount: 0, activeMode: null, seq: 0, currentRunKey: {} };
      turnStore[id] = turnObj;
      return turnObj;
    }

    function switchTraceTab(turnId, tab) {
      const stepsBtn = document.getElementById(`${turnId}-tab-steps`);
      const logsBtn = document.getElementById(`${turnId}-tab-logs`);
      const stepsBox = document.getElementById(`${turnId}-steps`);
      const logsBox = document.getElementById(`${turnId}-logs`);
      if (tab === "logs") {
        stepsBtn.classList.remove("active");
        logsBtn.classList.add("active");
        stepsBox.style.display = "none";
        logsBox.classList.add("active");
      } else {
        logsBtn.classList.remove("active");
        stepsBtn.classList.add("active");
        logsBox.classList.remove("active");
        stepsBox.style.display = "flex";
      }
    }

    function upsertStepCard(turn, key, title, statusText, detailHtml, isRunning) {
      const container = document.getElementById(`${turn.id}-steps`);
      let card = document.getElementById(`${turn.id}-step-${key}`);
      if (!card) {
        card = document.createElement("div");
        card.id = `${turn.id}-step-${key}`;
        container.appendChild(card);
      }
      card.className = "step-row" + (isRunning ? " running" : "");
      card.innerHTML = `
        <div class="step-row-head">
          <div class="step-row-title">${escapeHtml(title)}</div>
          <div class="step-row-tag">${escapeHtml(statusText)}</div>
        </div>
        <div class="step-row-detail">${detailHtml}</div>
      `;
      chatViewport.scrollTop = chatViewport.scrollHeight;
    }

    const NODE_FRIENDLY = {
      route_query: "4-Way Intent Router",
      direct_responder: "Direct Responder",
      planner: "Autonomous Query Planner",
      plan_approval: "Human Plan Approval",
      searcher: "Parallel Web Searcher",
      rag_searcher: "Local RAG (FAISS + FlashRank)",
      reflection: "Reflection Quality Auditor",
      writer: "Final Report Writer"
    };

    function applyRouteStyling(turn, mode) {
      turn.activeMode = mode;
      const badge = document.getElementById(`${turn.id}-sector-badge`);
      badge.textContent = `Sector: ${mode}`;
      badge.className = "meta-badge sector-" + mode.toLowerCase();
      highlightEdge(turn, "start", "done");

      if (mode === "DIRECT") {
        highlightEdge(turn, "direct", "active");
        ["planner", "plan_approval", "searcher", "rag_searcher", "reflection", "writer"].forEach(n =>
          setDiagramNodeState(turn, n, "dimmed")
        );
      } else if (mode === "DOC") {
        highlightEdge(turn, "doc", "active");
        ["direct_responder", "planner", "plan_approval"].forEach(n =>
          setDiagramNodeState(turn, n, "dimmed")
        );
      } else if (mode === "WEB") {
        highlightEdge(turn, "planner", "active");
        ["direct_responder", "rag_searcher"].forEach(n =>
          setDiagramNodeState(turn, n, "dimmed")
        );
      } else if (mode === "HYBRID") {
        highlightEdge(turn, "planner", "active");
        setDiagramNodeState(turn, "direct_responder", "dimmed");
      }
    }

    function handleStreamEvent(turn, ev) {
      const statusTextEl = document.getElementById(`${turn.id}-status-text`);
      const dotEl = document.getElementById(`${turn.id}-dot`);

      if (ev.type === "log") {
        const logsEl = document.getElementById(`${turn.id}-logs`);
        turn.logCount += 1;
        document.getElementById(`${turn.id}-log-count`).textContent = String(turn.logCount);
        logsEl.textContent += (turn.logCount > 1 ? "\n" : "") + ev.line;
        return;
      }

      if (ev.type === "node_start") {
        const node = ev.node;
        const label = NODE_FRIENDLY[node] || node;
        statusTextEl.textContent = `Active node: ${label}...`;
        setDiagramNodeState(turn, node, "active", "Running...");

        if (node === "planner") highlightEdge(turn, "planner", "done");
        if (node === "plan_approval") highlightEdge(turn, "approval", "done");
        if (node === "searcher" && (turn.activeMode === "WEB" || turn.activeMode === "HYBRID")) {
          highlightEdge(turn, "searcher", "done");
        }
        if (node === "rag_searcher") {
          highlightEdge(turn, turn.activeMode === "HYBRID" ? "hybrid" : "doc", "done");
        }
        if (node === "reflection") {
          highlightEdge(turn, turn.activeMode === "WEB" ? "reflect" : "rag-reflect", "done");
        }
        if (node === "writer") highlightEdge(turn, "writer", "done");

        const stepKey = `${node}_${++turn.seq}`;
        turn.currentRunKey[node] = stepKey;
        upsertStepCard(turn, stepKey, label, "Active", "Executing...", true);
        return;
      }

      if (ev.type === "route_decision") {
        applyRouteStyling(turn, ev.mode);
        setDiagramNodeState(turn, "route_query", "done", ev.mode);
        upsertStepCard(
          turn,
          "route_query_1",
          "4-Way Intent Router (route_query)",
          `Sector: ${ev.mode}`,
          `Triggered sector <b>${escapeHtml(ev.mode)}</b> &rarr; routing to <code>${escapeHtml(ev.target)}</code>.${ev.mode === "DIRECT" || ev.mode === "DOC" ? " Zero web API calls." : ""}`,
          false
        );
        return;
      }

      if (ev.type === "reflection_loop" && ev.action === "re_search") {
        highlightEdge(turn, "loop", "active");
        return;
      }

      if (ev.type === "node_complete") {
        const node = ev.node;
        const out = ev.output || {};
        const label = NODE_FRIENDLY[node] || node;
        if (node === "route_query") return;

        const stepKey = turn.currentRunKey[node] || `${node}_done_${++turn.seq}`;
        if (node === "planner") {
          const qs = out.queries || [];
          setDiagramNodeState(turn, "planner", "done", `${qs.length} queries`);
          const chips = qs.map((q, i) => `<span class="subquery-chip">${i + 1}. ${escapeHtml(q)}</span>`).join("");
          upsertStepCard(turn, stepKey, label, `${qs.length} sub-queries`, `<div class="step-chips">${chips}</div>`, false);
        } else if (node === "plan_approval") {
          const dec = out.decision === "cancelled" ? "Cancelled" : "Approved";
          const qs = out.approved_queries || [];
          setDiagramNodeState(turn, "plan_approval", "done", dec);
          if (out.decision === "cancelled") {
            highlightEdge(turn, "cancel", "done");
            setDiagramNodeState(turn, "searcher", "dimmed");
            setDiagramNodeState(turn, "reflection", "dimmed");
          }
          upsertStepCard(
            turn,
            stepKey,
            label,
            dec,
            out.decision === "cancelled"
              ? "Web search skipped; proceeding directly to synthesis."
              : `Approved <b>${qs.length}</b> sub-queries.`,
            false
          );
        } else if (node === "searcher") {
          const added = out.added_count ?? out.total_sources ?? 0;
          setDiagramNodeState(turn, "searcher", "done", `${out.total_sources || added} total`);
          const previews = (out.sources_preview || []).map(s => `<span class="subquery-chip">${escapeHtml(formatSourceLabel(s.title))}</span>`).join("");
          upsertStepCard(
            turn,
            stepKey,
            label,
            `+${added} web sources`,
            `Fetched ${added} web results in parallel.${previews ? `<div class="step-chips">${previews}</div>` : ""}`,
            false
          );
        } else if (node === "rag_searcher") {
          const added = out.added_count ?? out.total_sources ?? 0;
          setDiagramNodeState(turn, "rag_searcher", "done", `${added} chunks`);
          const previews = (out.sources_preview || []).map(s => `<span class="subquery-chip">${escapeHtml(formatSourceLabel(s.title))}</span>`).join("");
          upsertStepCard(
            turn,
            stepKey,
            label,
            `${added} local chunks`,
            `FAISS Top-12 &rarr; FlashRank Top-4 complete.${previews ? `<div class="step-chips">${previews}</div>` : ""}`,
            false
          );
        } else if (node === "reflection") {
          const pass = out.loop_count || 1;
          document.getElementById(`${turn.id}-loop-badge`).textContent = `Loop: ${pass}/2`;
          const isComplete = out.status === "COMPLETE" || out.is_sufficient === true;
          const subTxt = isComplete ? `Pass ${pass}: OK` : (pass < 2 ? `Pass ${pass}: Retry` : `Cap -> Writer`);
          setDiagramNodeState(turn, "reflection", "done", subTxt);
          const supp = (out.supplementary_queries || []).map(q => `<span class="subquery-chip">+ ${escapeHtml(q)}</span>`).join("");
          const tagTxt = isComplete ? "COMPLETE" : (pass < 2 ? "INCOMPLETE -> Loop 2" : "MAX CAP (2/2) -> Writer");
          upsertStepCard(
            turn,
            stepKey,
            `${label} (Pass #${pass})`,
            tagTxt,
            `${escapeHtml(out.critique || "Context audited.")}${supp ? `<div class="step-chips">${supp}</div>` : ""}`,
            false
          );
        } else if (node === "writer") {
          setDiagramNodeState(turn, "writer", "done", "Complete");
          highlightEdge(turn, "writer-end", "done");
          upsertStepCard(turn, stepKey, label, "Complete", `Generated report (${out.content_chars || 0} chars).`, false);
        } else if (node === "direct_responder") {
          setDiagramNodeState(turn, "direct_responder", "done", "Complete");
          highlightEdge(turn, "direct-end", "done");
          upsertStepCard(
            turn,
            stepKey,
            label,
            "Direct Reply",
            out.memory_summary ? "Answered with O(1) summarized memory." : "Answered directly (0 web calls).",
            false
          );
        }
        return;
      }

      if (ev.type === "interrupt") {
        dotEl.className = "pulse-ring waiting";
        statusTextEl.textContent = "Paused for Human Plan Approval";
        setDiagramNodeState(turn, "plan_approval", "waiting", "Need input");
        upsertStepCard(
          turn,
          turn.currentRunKey["plan_approval"] || "plan_approval_1",
          "Human Plan Approval",
          "Awaiting Decision",
          "Suspended in SQLite. Approve, edit, or cancel the search plan above.",
          true
        );

        const hitlBox = document.getElementById(`${turn.id}-hitl`);
        const listEl = document.getElementById(`${turn.id}-hitl-queries`);
        const queries = ev.search_queries || [];
        listEl.innerHTML = queries.map((q, idx) =>
          `<input type="text" class="hitl-query-input" data-idx="${idx}" value="${escapeHtml(q)}" />`
        ).join("");
        hitlBox.classList.add("visible");
        chatViewport.scrollTop = chatViewport.scrollHeight;
        return;
      }

      if (ev.type === "final_output") {
        dotEl.className = "pulse-ring done";
        statusTextEl.textContent = ev.elapsed_s ? `Completed in ${ev.elapsed_s}s` : "Completed";

        const endCircle = document.getElementById(`${turn.id}-node-end-circle`);
        if (endCircle) {
          endCircle.setAttribute("fill", "#ecfdf5");
          endCircle.setAttribute("stroke", "#059669");
        }

        turn.markdown = ev.content || "";
        const finalCard = document.getElementById(`${turn.id}-final`);
        document.getElementById(`${turn.id}-final-label`).textContent =
          `Final Output · ${(ev.research_mode || "direct").toUpperCase()} · ${ev.sources_count || 0} sources`;
        document.getElementById(`${turn.id}-final-body`).innerHTML = renderSafeMarkdown(turn.markdown);

        const sources = ev.sources || [];
        if (sources.length > 0) {
          document.getElementById(`${turn.id}-sources-wrap`).style.display = "block";
          document.getElementById(`${turn.id}-sources-title`).textContent = `Sources (${sources.length})`;
          document.getElementById(`${turn.id}-sources-chips`).innerHTML = sources.map(s => {
            const prefix = s.source_type === "document" ? "DOC" : "WEB";
            const cleanTitle = formatSourceLabel(s.title);
            const inner = `<span class="source-prefix">${prefix}</span><span>${escapeHtml(cleanTitle)}</span>`;
            if (s.url) {
              return `<a class="source-chip" href="${escapeHtml(s.url)}" target="_blank" rel="noopener noreferrer" title="${escapeHtml(s.snippet)}">${inner}</a>`;
            }
            return `<span class="source-chip" title="${escapeHtml(s.snippet)}">${inner}</span>`;
          }).join("");
        }

        finalCard.classList.add("visible");
        chatViewport.scrollTop = chatViewport.scrollHeight;
        return;
      }

      if (ev.type === "error") {
        dotEl.className = "pulse-ring error";
        statusTextEl.textContent = "Execution Error";
        const errEl = document.getElementById(`${turn.id}-error`);
        errEl.textContent = "Execution failed: " + (ev.message || "Unknown error");
        errEl.classList.add("visible");
      }
    }

    async function readSseStream(response, turn) {
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        const frames = buffer.split("\n\n");
        buffer = frames.pop() || "";
        for (const frame of frames) {
          for (const line of frame.split("\n")) {
            if (line.startsWith("data: ")) {
              try {
                const payload = JSON.parse(line.slice(6));
                handleStreamEvent(turn, payload);
              } catch (_) {}
            }
          }
        }
      }
    }

    async function submitComposer() {
      if (isBusy) return;
      const query = queryInput.value.trim();
      if (!query) return;

      const providerCfg = ensureProviderReady();
      if (!providerCfg.ok) return;

      isBusy = true;
      sendBtn.disabled = true;
      welcomeSpacer.classList.add("hidden");
      quickSection.classList.add("hidden");
      composerDock.classList.remove("welcome-mode");
      queryInput.value = "";
      queryInput.style.height = "auto";

      const turn = createTurnCard(query);
      activeTurn = turn;

      try {
        const res = await fetch("/api/research/stream", {
          method: "POST",
          headers: apiHeaders({ "Content-Type": "application/json" }),
          body: JSON.stringify({
            query,
            thread_id: threadId,
            provider: providerCfg.provider,
            model: providerCfg.model,
            api_key: providerCfg.api_key
          }),
        });
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(err.detail || "Streaming request failed");
        }
        await readSseStream(res, turn);
      } catch (err) {
        handleStreamEvent(turn, { type: "error", message: err.message });
      } finally {
        isBusy = false;
        sendBtn.disabled = false;
        await refreshChatHistory();
      }
    }

    async function submitHitlDecision(turnId, action) {
      if (!activeTurn || activeTurn.id !== turnId || isBusy) return;

      const providerCfg = ensureProviderReady();
      if (!providerCfg.ok) return;

      isBusy = true;
      sendBtn.disabled = true;

      const hitlBox = document.getElementById(`${turnId}-hitl`);
      const inputs = Array.from(document.querySelectorAll(`#${turnId}-hitl-queries .hitl-query-input`));
      const editedQueries = inputs.map(el => el.value.trim()).filter(Boolean);

      ["approve", "edit", "cancel"].forEach(b => {
        const btn = document.getElementById(`${turnId}-btn-${b}`);
        if (btn) btn.disabled = true;
      });

      const dotEl = document.getElementById(`${turnId}-dot`);
      dotEl.className = "pulse-ring";
      document.getElementById(`${turnId}-status-text`).textContent =
        action === "cancel" ? "Resuming to Writer..." : "Resuming after approval...";
      hitlBox.classList.remove("visible");

      try {
        const res = await fetch("/api/research/resume/stream", {
          method: "POST",
          headers: apiHeaders({ "Content-Type": "application/json" }),
          body: JSON.stringify({
            thread_id: threadId,
            action,
            custom_queries: action === "edit" ? editedQueries : [],
            provider: providerCfg.provider,
            model: providerCfg.model,
            api_key: providerCfg.api_key
          }),
        });
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(err.detail || "Resume failed");
        }
        await readSseStream(res, activeTurn);
      } catch (err) {
        handleStreamEvent(activeTurn, { type: "error", message: err.message });
      } finally {
        isBusy = false;
        sendBtn.disabled = false;
        await refreshChatHistory();
      }
    }

    function copyTurnMarkdown(turnId) {
      const t = turnStore[turnId];
      if (!t || !t.markdown) return;
      navigator.clipboard.writeText(t.markdown).then(() => {
        const btn = document.getElementById(`${turnId}-copy-btn`);
        if (btn) {
          btn.textContent = "Copied!";
          setTimeout(() => { btn.textContent = "Copy"; }, 1400);
        }
      });
    }

    function downloadTurnMarkdown(turnId) {
      const t = turnStore[turnId];
      if (!t || !t.markdown) return;
      const blob = new Blob([t.markdown], { type: "text/markdown" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `nexus_output_${new Date().toISOString().slice(0, 10)}.md`;
      a.click();
      URL.revokeObjectURL(url);
    }

    async function handleFileUpload(event) {
      const file = event.target.files[0];
      if (!file) return;

      const banner = document.getElementById("upload-banner");
      const textEl = document.getElementById("upload-banner-text");
      banner.className = "upload-banner visible";
      textEl.textContent = `Uploading "${file.name}"...`;

      const formData = new FormData();
      formData.append("file", file);

      try {
        const res = await fetch("/api/upload", { method: "POST", body: formData });
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(err.detail || "Upload failed");
        }
        const data = await res.json();
        banner.className = "upload-banner visible success";
        textEl.textContent = `Uploaded "${data.filename}" (${data.chunks_ingested} chunks)`;
      } catch (err) {
        banner.className = "upload-banner visible error";
        textEl.textContent = `Upload failed: ${err.message}`;
      } finally {
        event.target.value = "";
      }
    }

    renderProviderControls();
    loadProviders();
    refreshChatHistory();
  </script>
</body>
</html>
"""
