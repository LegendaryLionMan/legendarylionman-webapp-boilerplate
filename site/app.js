/* WebApp Starter — Zero-Build Interactive Controller (Mobile, Tablet & Desktop 3-Pane) */
(function () {
  "use strict";

  var THEME_KEY = "webapp_starter_theme";
  var CHECKLIST_KEY = "webapp_starter_checklist_v1";

  var THEMES = [
    { id: "midnight-gold", label: "Midnight Gold", metaColor: "#090e1c" },
    { id: "daylight-slate", label: "Daylight Slate", metaColor: "#f8fafc" },
    { id: "tokyo-night", label: "Tokyo Night", metaColor: "#1a1b26" }
  ];

  /* The command preview never contains the prompt itself: the prompt is saved as a
     UTF-8 file and `cli mmx` reads it, so quotes, apostrophes, line breaks and Unicode
     reach MiniMax exactly as typed, in any shell. `runs` shows the pinned mmx flags. */
  var PROMPT_FILE = "prompt.txt";
  var CLI = "python -m webapp_starter.cli mmx ";
  var MODALITIES = {
    text: {
      model: "MiniMax-M4",
      caveat: "Never combine --quiet with --output json on text chat.",
      command: CLI + "text --prompt-file " + PROMPT_FILE,
      runs: "mmx text chat --model MiniMax-M4 --max-tokens 4096 --message user:<prompt.txt> --output json"
    },
    image: {
      model: "MiniMax-H3-Image",
      caveat: "Use --aspect-ratio and --out (not --aspect / --output); pass 1-16 --image refs for consistency.",
      command: CLI + "image --prompt-file " + PROMPT_FILE + " --out asset.jpg",
      runs: "mmx image generate --model MiniMax-H3-Image --prompt <prompt.txt> --out asset.jpg --aspect-ratio 3:2 --area 2K --output-format jpg --quiet"
    },
    video: {
      model: "MiniMax-H3",
      caveat: "Check `mmx quota show` before video batches (4-15s clips, 768P/2K).",
      command: CLI + "video --prompt-file " + PROMPT_FILE + " --out clip.mp4",
      runs: "mmx video generate --model MiniMax-H3 --prompt <prompt.txt> --duration 5 --resolution 768P --ratio 16:9 --download clip.mp4 --quiet"
    },
    speech: {
      model: "speech-2.8-hd",
      caveat: "On Windows, use speech_synthesize_direct() (t2a_v2 HTTPS) when exact voice_modify or zero truncation is required.",
      command: CLI + "speech --prompt-file " + PROMPT_FILE + " --out narration.mp3",
      runs: "mmx speech synthesize --model speech-2.8-hd --text <prompt.txt> --voice English_expressive_narrator --format mp3 --out narration.mp3"
    },
    asr: {
      model: "asr-1.0",
      caveat: "Supports word-level timestamps via --response-format verbose_json --timestamp-level word.",
      command: CLI + "asr --input narration.mp3",
      runs: "mmx speech transcribe --model asr-1.0 --file narration.mp3 --response-format verbose_json --timestamp-level word",
      noPrompt: true
    },
    vision: {
      model: "MiniMax-VLM",
      caveat: "Ideal for automated layout, contrast, and visual consistency QA.",
      command: CLI + "vision --input qa_screenshots/05_desktop_3pane.png --prompt-file " + PROMPT_FILE,
      runs: "mmx vision describe --image qa_screenshots/05_desktop_3pane.png --prompt <prompt.txt> --output json --quiet"
    },
    music: {
      model: "music-3.0",
      caveat: "music-3.0 runs via WEBAPP_STARTER_MUSIC_API_URL (legacy music-2.6 and older are blocked).",
      command: CLI + "music --prompt-file " + PROMPT_FILE,
      runs: "mmx.music_generate(prompt=<prompt.txt>) with music-3.0"
    }
  };

  var state = {
    view: "workspace",
    theme: document.documentElement.getAttribute("data-theme") || "midnight-gold",
    modality: "text",
    railCollapsed: false
  };

  var toastTimer = null;

  function $(id) {
    return document.getElementById(id);
  }

  function showToast(message) {
    var toast = $("toast");
    if (!toast) return;
    toast.textContent = message;
    toast.hidden = false;
    if (toastTimer) window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(function () {
      toast.hidden = true;
    }, 2400);
  }

  function applyTheme(themeId, persist) {
    var found = THEMES.find(function (t) { return t.id === themeId; }) || THEMES[0];
    state.theme = found.id;
    document.documentElement.setAttribute("data-theme", found.id);

    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", found.metaColor);

    var label = $("theme-label");
    if (label) label.textContent = found.label;

    var inspTheme = $("insp-theme");
    if (inspTheme) inspTheme.textContent = found.id;

    document.querySelectorAll("[data-set-theme]").forEach(function (btn) {
      var active = btn.getAttribute("data-set-theme") === found.id;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", String(active));
    });

    if (persist !== false) {
      try {
        localStorage.setItem(THEME_KEY, found.id);
      } catch (_err) {
        /* ignore */
      }
    }
  }

  function cycleTheme() {
    var idx = THEMES.findIndex(function (t) { return t.id === state.theme; });
    var next = THEMES[(idx + 1) % THEMES.length];
    applyTheme(next.id, true);
    showToast("Theme: " + next.label);
  }

  function switchView(viewName) {
    var mmxEnabled = document.documentElement.getAttribute("data-mmx-enabled") !== "false";
    if (viewName === "models" && !mmxEnabled) {
      viewName = "workspace";
    }
    var target = $("view-" + viewName);
    if (!target) return;
    state.view = viewName;

    document.querySelectorAll(".view-panel").forEach(function (panel) {
      var active = panel.id === "view-" + viewName;
      panel.classList.toggle("is-active", active);
      panel.hidden = !active;
    });

    document.querySelectorAll("[data-view]").forEach(function (btn) {
      var active = btn.getAttribute("data-view") === viewName;
      btn.classList.toggle("is-active", active);
      if (btn.getAttribute("role") === "tab") {
        btn.setAttribute("aria-selected", String(active));
        /* Roving tabindex: Tab reaches only the selected tab; arrow keys move between tabs. */
        btn.setAttribute("tabindex", active ? "0" : "-1");
      } else if (active) {
        btn.setAttribute("aria-current", "page");
      } else {
        btn.removeAttribute("aria-current");
      }
    });
  }

  function toggleSidebar() {
    var shell = $("studio-shell");
    var btn = $("sidebar-toggle-btn");
    if (!shell) return;
    state.railCollapsed = !state.railCollapsed;
    shell.classList.toggle("is-rail-collapsed", state.railCollapsed);
    if (btn) btn.setAttribute("aria-expanded", String(!state.railCollapsed));
  }

  function isVisible(el) {
    return !!el && el.isConnected && el.getClientRects().length > 0 && !el.closest("[inert]");
  }

  /* Give focus back to the control that opened an overlay, or to the main area when
     that control is gone or hidden (removed, or the layout changed). */
  function restoreFocus(opener) {
    if (isVisible(opener)) opener.focus();
    else if ($("main-workspace")) $("main-workspace").focus();
  }

  /* Below 1200px the inspector is a slide-over drawer; from 1200px it is docked. */
  var desktopQuery = window.matchMedia ? window.matchMedia("(min-width: 1200px)") : null;
  var drawerOpener = null;
  var drawerInerted = [];

  /* Everything outside ``keep`` (siblings at each level up to <body>), so only ``keep`` stays reachable. */
  function outside(keep) {
    var found = [];
    for (var node = keep; node && node !== document.body; node = node.parentElement) {
      Array.prototype.forEach.call(node.parentElement ? node.parentElement.children : [], function (sibling) {
        if (sibling !== node && sibling.tagName !== "SCRIPT" && sibling.tagName !== "DIALOG") found.push(sibling);
      });
    }
    return found;
  }

  var FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])';

  /* Tab and Shift+Tab wrap inside an open overlay instead of leaving it. */
  function trapTab(container, ev) {
    if (ev.key !== "Tab") return;
    var items = Array.prototype.slice.call(container.querySelectorAll(FOCUSABLE)).filter(isVisible);
    if (!items.length) {
      ev.preventDefault();
      return;
    }
    var first = items[0];
    var last = items[items.length - 1];
    if (ev.shiftKey && (document.activeElement === first || !container.contains(document.activeElement))) {
      ev.preventDefault();
      last.focus();
    } else if (!ev.shiftKey && (document.activeElement === last || !container.contains(document.activeElement))) {
      ev.preventDefault();
      first.focus();
    }
  }

  function isDrawerMode() {
    return !(desktopQuery && desktopQuery.matches);
  }

  function isDrawerOpen() {
    var inspector = $("right-inspector");
    return !!inspector && inspector.classList.contains("is-open");
  }

  /* One place keeps class, backdrop, ARIA, inert, scroll lock and focus in step. */
  function setInspectorDrawer(open, restore) {
    var inspector = $("right-inspector");
    var backdrop = $("drawer-backdrop");
    var trigger = $("inspector-toggle-btn");
    if (!inspector) return;
    var wasOpen = isDrawerOpen();
    var drawerOpen = !!open && isDrawerMode();
    inspector.classList.toggle("is-open", drawerOpen);
    if (backdrop) backdrop.hidden = !drawerOpen;
    if (trigger) trigger.setAttribute("aria-expanded", String(drawerOpen));
    /* A closed drawer sits off-screen: keep it out of the Tab order and the accessibility tree. */
    inspector.toggleAttribute("inert", isDrawerMode() && !drawerOpen);
    /* An open drawer is modal: the rest of the page cannot be reached or scrolled. */
    drawerInerted.forEach(function (el) { el.removeAttribute("inert"); });
    /* The backdrop stays live: tapping it is how a pointer closes the drawer. It holds nothing focusable. */
    drawerInerted = drawerOpen ? outside(inspector).filter(function (el) {
      return el !== backdrop && !el.hasAttribute("inert");
    }) : [];
    drawerInerted.forEach(function (el) { el.setAttribute("inert", ""); });
    document.body.classList.toggle("has-drawer-open", drawerOpen);
    if (drawerOpen && !wasOpen) {
      drawerOpener = document.activeElement;
      var closeBtn = $("inspector-close-btn");
      if (closeBtn) closeBtn.focus();
    } else if (!drawerOpen && wasOpen) {
      var opener = drawerOpener;
      drawerOpener = null;
      if (restore !== false) restoreFocus(opener);
    }
  }

  /* Resizing across 1200px: drop any drawer state that no longer applies. */
  function reconcileLayout() {
    var focusInside = $("right-inspector") && $("right-inspector").contains(document.activeElement);
    setInspectorDrawer(false, false);
    if (focusInside && isDrawerMode()) restoreFocus($("inspector-toggle-btn"));
  }

  var dialogOpener = null;

  function shortcutsDialog() {
    var dialog = $("shortcuts-modal");
    return dialog && typeof dialog.showModal === "function" ? dialog : null;
  }

  function isDialogOpen() {
    var dialog = shortcutsDialog();
    return !!dialog && dialog.open;
  }

  function setShortcutsModal(open) {
    var dialog = shortcutsDialog();
    if (!dialog) return;
    if (open && !dialog.open) {
      dialogOpener = document.activeElement;
      dialog.showModal();
      var closeBtn = $("shortcuts-close-btn");
      if (closeBtn) closeBtn.focus();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }

  /* Tabs: arrow keys, Home and End move between the visible tabs of one tab list. */
  function onTabKeydown(ev) {
    var keys = ["ArrowRight", "ArrowLeft", "Home", "End"];
    if (keys.indexOf(ev.key) === -1) return;
    var list = ev.currentTarget;
    var tabs = Array.prototype.slice.call(list.querySelectorAll('[role="tab"]')).filter(isVisible);
    var index = tabs.indexOf(document.activeElement);
    if (index === -1 || !tabs.length) return;
    ev.preventDefault();
    var next = ev.key === "Home" ? 0
      : ev.key === "End" ? tabs.length - 1
      : (index + (ev.key === "ArrowRight" ? 1 : -1) + tabs.length) % tabs.length;
    switchView(tabs[next].getAttribute("data-view"));
    tabs[next].focus();
  }

  function renderModality() {
    var spec = MODALITIES[state.modality] || MODALITIES.text;
    var input = $("sandbox-prompt");
    var cmdEl = $("sandbox-command");
    var caveatEl = $("sandbox-caveat");
    var inspModel = $("insp-model");

    if (cmdEl) cmdEl.textContent = spec.command + "\n# runs: " + spec.runs;
    var saveBtn = $("save-prompt-btn");
    if (saveBtn) saveBtn.hidden = !!spec.noPrompt;
    if (caveatEl) caveatEl.textContent = spec.caveat;
    if (inspModel) inspModel.textContent = spec.model;

    document.querySelectorAll("[data-modality]").forEach(function (btn) {
      var active = btn.getAttribute("data-modality") === state.modality;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", String(active));
    });
  }

  function updateChecklistProgress() {
    var boxes = Array.prototype.slice.call(document.querySelectorAll("#starter-checklist input[type='checkbox']"));
    var done = boxes.filter(function (b) { return b.checked; }).length;
    var pill = $("checklist-progress");
    if (pill) pill.textContent = done + " / " + boxes.length + " done";

    var map = {};
    boxes.forEach(function (b) {
      map[b.getAttribute("data-task-id")] = b.checked;
    });
    try {
      localStorage.setItem(CHECKLIST_KEY, JSON.stringify(map));
    } catch (_err) {
      /* ignore */
    }
  }

  function hydrateChecklist() {
    var saved = {};
    try {
      saved = JSON.parse(localStorage.getItem(CHECKLIST_KEY) || "{}") || {};
    } catch (_err) {
      saved = {};
    }
    document.querySelectorAll("#starter-checklist input[type='checkbox']").forEach(function (box) {
      var id = box.getAttribute("data-task-id");
      if (saved[id] === true) box.checked = true;
      box.addEventListener("change", updateChecklistProgress);
    });
    updateChecklistProgress();
  }

  function updateDiagnostics() {
    var w = window.innerWidth;
    var h = window.innerHeight;
    var bp = w < 768 ? "Mobile" : w < 1024 ? "Tablet" : w < 1200 ? "Tablet-L / Desktop" : "Desktop 3-Pane";

    var vEl = $("insp-viewport");
    var bEl = $("insp-breakpoint");
    var mEl = $("metric-breakpoint");
    var nEl = $("insp-network");
    var motEl = $("insp-motion");

    if (vEl) vEl.textContent = w + " × " + h + " px";
    if (bEl) bEl.textContent = bp;
    if (mEl) mEl.textContent = bp;
    if (nEl) nEl.textContent = navigator.onLine ? "Online" : "Offline";
    if (motEl) {
      var reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      motEl.textContent = reduced ? "Reduced" : "Standard";
    }
  }

  function copyText(text, label) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () {
        showToast(label + " copied");
      }).catch(function () {
        showToast(label + " ready to copy");
      });
    } else {
      showToast(label + " ready to copy");
    }
  }

  function wireEvents() {
    document.querySelectorAll("[data-view]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        switchView(btn.getAttribute("data-view"));
      });
    });

    document.querySelectorAll("[data-set-theme]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        applyTheme(btn.getAttribute("data-set-theme"), true);
        showToast("Theme: " + btn.textContent.trim());
      });
    });

    var themeBtn = $("theme-toggle-btn");
    if (themeBtn) themeBtn.addEventListener("click", cycleTheme);

    var sidebarBtn = $("sidebar-toggle-btn");
    if (sidebarBtn) sidebarBtn.addEventListener("click", toggleSidebar);

    var inspToggle = $("inspector-toggle-btn");
    if (inspToggle) {
      inspToggle.addEventListener("click", function () {
        var open = !$("right-inspector").classList.contains("is-open");
        setInspectorDrawer(open);
      });
    }

    var inspClose = $("inspector-close-btn");
    if (inspClose) inspClose.addEventListener("click", function () { setInspectorDrawer(false); });

    var drawerBackdrop = $("drawer-backdrop");
    if (drawerBackdrop) drawerBackdrop.addEventListener("click", function () { setInspectorDrawer(false); });

    var shortcutsBtn = $("shortcuts-btn");
    if (shortcutsBtn) shortcutsBtn.addEventListener("click", function () { setShortcutsModal(true); });

    var shortcutsClose = $("shortcuts-close-btn");
    if (shortcutsClose) shortcutsClose.addEventListener("click", function () { setShortcutsModal(false); });

    var shortcutsModal = shortcutsDialog();
    if (shortcutsModal) {
      /* A click or tap outside the card lands on the dialog itself (its backdrop). */
      shortcutsModal.addEventListener("click", function (ev) {
        if (ev.target === shortcutsModal) setShortcutsModal(false);
      });
      shortcutsModal.addEventListener("keydown", function (ev) { trapTab(shortcutsModal, ev); });
      shortcutsModal.addEventListener("close", function () {
        /* The browser already returns focus to the opener when it can. This runs a task
           later, so it only steps in when focus was left nowhere (opener removed or hidden),
           never over a move made since (another overlay closing, for example). */
        var opener = dialogOpener;
        dialogOpener = null;
        var active = document.activeElement;
        if (!active || active === document.body || shortcutsModal.contains(active)) restoreFocus(opener);
      });
    }

    var inspectorPanel = $("right-inspector");
    if (inspectorPanel) {
      inspectorPanel.addEventListener("keydown", function (ev) {
        if (isDrawerOpen()) trapTab(inspectorPanel, ev);
      });
    }

    document.querySelectorAll('[role="tablist"]').forEach(function (list) {
      list.addEventListener("keydown", onTabKeydown);
    });

    if (desktopQuery) {
      if (desktopQuery.addEventListener) desktopQuery.addEventListener("change", reconcileLayout);
      else if (desktopQuery.addListener) desktopQuery.addListener(reconcileLayout);
    }

    document.querySelectorAll("[data-modality]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        state.modality = btn.getAttribute("data-modality");
        renderModality();
      });
    });

    var promptInput = $("sandbox-prompt");
    if (promptInput) promptInput.addEventListener("input", renderModality);

    var copyMmx = $("copy-mmx-btn");
    if (copyMmx) {
      copyMmx.addEventListener("click", function () {
        copyText((MODALITIES[state.modality] || MODALITIES.text).command, "MiniMax command");
      });
    }

    var savePrompt = $("save-prompt-btn");
    if (savePrompt) {
      savePrompt.addEventListener("click", function () {
        var input = $("sandbox-prompt");
        var text = input ? input.value : "";
        if (!text.trim()) {
          showToast("Type a prompt first");
          return;
        }
        /* Exactly what was typed, as UTF-8: no quoting, no escaping. */
        var blob = new Blob([text], { type: "text/plain;charset=utf-8" });
        var link = document.createElement("a");
        link.href = URL.createObjectURL(blob);
        link.download = PROMPT_FILE;
        document.body.appendChild(link);
        link.click();
        link.remove();
        window.setTimeout(function () { URL.revokeObjectURL(link.href); }, 1000);
        showToast(PROMPT_FILE + " saved");
      });
    }

    var copyBoot = $("copy-bootstrap-btn");
    if (copyBoot) {
      copyBoot.addEventListener("click", function () {
        copyText('python tools/bootstrap.py --name "My Studio" --slug my-studio --render-banner', "Bootstrap command");
      });
    }

    var resetBtn = $("reset-checklist-btn");
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        document.querySelectorAll("#starter-checklist input[type='checkbox']").forEach(function (b) {
          b.checked = false;
        });
        updateChecklistProgress();
        showToast("Checklist reset");
      });
    }

    document.addEventListener("keydown", function (ev) {
      var tag = (ev.target && ev.target.tagName) ? ev.target.tagName.toLowerCase() : "";
      var typing = tag === "input" || tag === "textarea" || tag === "select";

      /* The open dialog owns the keyboard: the browser closes it on Escape, and no
         shortcut may change the page behind it. */
      if (isDialogOpen()) return;

      if (ev.key === "Escape") {
        /* Close only the uppermost overlay. */
        if (isDrawerOpen()) {
          setInspectorDrawer(false);
          return;
        }
        var toast = $("toast");
        if (toast) toast.hidden = true;
        return;
      }
      if (isDrawerOpen() && ev.key !== "?") return;
      if (typing || ev.ctrlKey || ev.metaKey || ev.altKey) return;

      if (ev.key === "1") switchView("workspace");
      else if (ev.key === "2") switchView("models");
      else if (ev.key === "3") switchView("offline");
      else if (ev.key === "t" || ev.key === "T") cycleTheme();
      else if (ev.key === "[") toggleSidebar();
      else if (ev.key === "?") setShortcutsModal(true);
    });

    window.addEventListener("resize", updateDiagnostics);
    window.addEventListener("online", updateDiagnostics);
    window.addEventListener("offline", updateDiagnostics);
  }

  applyTheme(state.theme, false);
  hydrateChecklist();
  renderModality();
  updateDiagnostics();
  wireEvents();
  setInspectorDrawer(false, false);
  switchView(state.view);
})();
