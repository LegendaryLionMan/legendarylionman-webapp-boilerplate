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

  var MODALITIES = {
    text: {
      model: "MiniMax-M4",
      caveat: "Never combine --quiet with --output json on text chat.",
      buildCmd: function (p) {
        return 'mmx text chat --model MiniMax-M4 --max-tokens 4096 --message "user:' + p + '" --output json';
      }
    },
    image: {
      model: "MiniMax-H3-Image",
      caveat: "Use --aspect-ratio and --out (not --aspect / --output); pass 1-16 --image refs for consistency.",
      buildCmd: function (p) {
        return 'mmx image generate --model MiniMax-H3-Image --aspect-ratio 3:2 --area 2K --output-format jpg --prompt "' + p + '" --out asset.jpg --quiet';
      }
    },
    video: {
      model: "MiniMax-H3",
      caveat: "Check `mmx quota show` before video batches (4-15s clips, 768P/2K).",
      buildCmd: function (p) {
        return 'mmx video generate --model MiniMax-H3 --duration 5 --resolution 768P --ratio 16:9 --prompt "' + p + '" --download clip.mp4 --quiet';
      }
    },
    speech: {
      model: "speech-2.8-hd",
      caveat: "On Windows, use speech_synthesize_direct() (t2a_v2 HTTPS) when exact voice_modify or zero truncation is required.",
      buildCmd: function (p) {
        return 'mmx speech synthesize --model speech-2.8-hd --voice English_expressive_narrator --format mp3 --text "' + p + '" --out narration.mp3';
      }
    },
    asr: {
      model: "asr-1.0",
      caveat: "Supports word-level timestamps via --response-format verbose_json --timestamp-level word.",
      buildCmd: function () {
        return "mmx speech transcribe --model asr-1.0 --file narration.mp3 --response-format verbose_json --timestamp-level word";
      }
    },
    vision: {
      model: "MiniMax-VLM",
      caveat: "Ideal for automated layout, contrast, and visual consistency QA.",
      buildCmd: function (p) {
        return 'mmx vision describe --image qa_screenshots/05_desktop_3pane.png --prompt "' + p + '" --output json --quiet';
      }
    },
    music: {
      model: "music-3.0",
      caveat: "music-3.0 runs via WEBAPP_STARTER_MUSIC_API_URL (legacy music-2.6 and older are blocked).",
      buildCmd: function (p) {
        return 'python -c "from pathlib import Path; from webapp_starter import mmx; print(mmx.music_generate(output_dir=Path(\'dist\'), prompt=\'' + p.replace(/'/g, "") + '\'))"';
      }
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

  function setInspectorDrawer(open) {
    var inspector = $("right-inspector");
    var backdrop = $("drawer-backdrop");
    var trigger = $("inspector-toggle-btn");
    if (!inspector) return;
    inspector.classList.toggle("is-open", open);
    if (backdrop) backdrop.hidden = !open;
    if (trigger) trigger.setAttribute("aria-expanded", String(open));
  }

  function setShortcutsModal(open) {
    var modal = $("shortcuts-modal");
    if (!modal) return;
    modal.hidden = !open;
    if (open) {
      var closeBtn = $("shortcuts-close-btn");
      if (closeBtn) closeBtn.focus();
    }
  }

  function renderModality() {
    var spec = MODALITIES[state.modality] || MODALITIES.text;
    var input = $("sandbox-prompt");
    var cmdEl = $("sandbox-command");
    var caveatEl = $("sandbox-caveat");
    var inspModel = $("insp-model");

    var safePrompt = (input ? input.value : "").trim() || "Build a responsive offline-capable web studio";
    safePrompt = safePrompt.replace(/"/g, "'");

    if (cmdEl) cmdEl.textContent = spec.buildCmd(safePrompt);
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

    var shortcutsModal = $("shortcuts-modal");
    if (shortcutsModal) {
      shortcutsModal.addEventListener("click", function (ev) {
        if (ev.target === shortcutsModal) setShortcutsModal(false);
      });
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
        var cmd = $("sandbox-command") ? $("sandbox-command").textContent : "";
        copyText(cmd, "MiniMax command");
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

      if (ev.key === "Escape") {
        setShortcutsModal(false);
        setInspectorDrawer(false);
        var toast = $("toast");
        if (toast) toast.hidden = true;
        return;
      }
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
})();
