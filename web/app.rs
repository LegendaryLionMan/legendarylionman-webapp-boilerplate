//! Browser application logic, compiled directly to wasm32-unknown-unknown.
//! The JavaScript host supplies browser primitives through this small ABI.
use std::cell::RefCell;

#[link(wasm_import_module = "browser")]
unsafe extern "C" {
    fn select(node: u32, selector: *const u8, len: usize, index: i32) -> u32;
    fn get_string(
        node: u32,
        key: *const u8,
        len: usize,
        attr: i32,
        out: *mut u8,
        cap: usize,
    ) -> usize;
    fn get_number(node: u32, key: *const u8, len: usize) -> i32;
    fn get_ref(node: u32, key: *const u8, len: usize) -> u32;
    fn set_string(node: u32, key: *const u8, len: usize, value: *const u8, size: usize, attr: i32);
    fn set_bool(node: u32, key: *const u8, len: usize, value: i32, attr: i32);
    fn has_attr(node: u32, key: *const u8, len: usize) -> i32;
    fn toggle_class(node: u32, key: *const u8, len: usize, value: i32);
    fn contains(node: u32, child: u32) -> i32;
    fn visible(node: u32) -> i32;
    fn invoke(node: u32, method: *const u8, len: usize);
    fn has_method(node: u32, method: *const u8, len: usize) -> i32;
    fn media_query(query: *const u8, len: usize) -> u32;
    fn listen(node: u32, event: *const u8, len: usize, handler: u32);
    fn storage_bool(key: *const u8, len: usize, field: *const u8, field_len: usize) -> i32;
    fn storage_set(key: *const u8, len: usize, value: *const u8, size: usize);
    fn timeout(ms: u32, handler: u32) -> u32;
    fn cancel_timeout(timer: u32);
    fn clipboard(text: *const u8, len: usize, handler: u32);
    fn download(text: *const u8, len: usize, filename: *const u8, name_len: usize);
}

#[derive(Clone, Copy, PartialEq, Eq, Default)]
struct Node(u32);

const DOCUMENT: Node = Node(1);
const WINDOW: Node = Node(2);
const EVENT: Node = Node(3);

impl Node {
    fn find(self, selector: &str) -> Self {
        Self(unsafe { select(self.0, selector.as_ptr(), selector.len(), 0) })
    }

    fn all(self, selector: &str) -> Vec<Self> {
        let count = unsafe { select(self.0, selector.as_ptr(), selector.len(), -1) };
        (0..count)
            .map(|index| {
                Self(unsafe { select(self.0, selector.as_ptr(), selector.len(), index as i32) })
            })
            .collect()
    }

    fn present(self) -> bool {
        self.0 != 0
    }

    fn string(self, key: &str, attr: bool) -> String {
        let size = unsafe {
            get_string(
                self.0,
                key.as_ptr(),
                key.len(),
                attr as i32,
                std::ptr::null_mut(),
                0,
            )
        };
        if size == 0 {
            return String::new();
        }
        let mut bytes = vec![0; size];
        unsafe {
            get_string(
                self.0,
                key.as_ptr(),
                key.len(),
                attr as i32,
                bytes.as_mut_ptr(),
                size,
            );
        }
        String::from_utf8_lossy(&bytes).into_owned()
    }

    fn attr(self, key: &str) -> String {
        self.string(key, true)
    }

    fn prop(self, key: &str) -> String {
        self.string(key, false)
    }

    fn number(self, key: &str) -> i32 {
        unsafe { get_number(self.0, key.as_ptr(), key.len()) }
    }

    fn flag(self, key: &str) -> bool {
        self.number(key) != 0
    }

    fn related(self, key: &str) -> Self {
        Self(unsafe { get_ref(self.0, key.as_ptr(), key.len()) })
    }

    fn write(self, key: &str, value: &str, attr: bool) {
        unsafe {
            set_string(
                self.0,
                key.as_ptr(),
                key.len(),
                value.as_ptr(),
                value.len(),
                attr as i32,
            )
        }
    }

    fn text(self, value: &str) {
        self.write("textContent", value, false);
    }

    fn set_attr(self, key: &str, value: &str) {
        self.write(key, value, true);
    }

    fn aria(self, key: &str, value: bool) {
        self.set_attr(key, if value { "true" } else { "false" });
    }

    fn boolean(self, key: &str, value: bool, attr: bool) {
        unsafe { set_bool(self.0, key.as_ptr(), key.len(), value as i32, attr as i32) }
    }

    fn hidden(self, hidden: bool) {
        self.boolean("hidden", hidden, false);
    }

    fn has_attr(self, key: &str) -> bool {
        unsafe { has_attr(self.0, key.as_ptr(), key.len()) != 0 }
    }

    fn class(self, key: &str, active: bool) {
        unsafe { toggle_class(self.0, key.as_ptr(), key.len(), active as i32) }
    }

    fn visible(self) -> bool {
        unsafe { visible(self.0) != 0 }
    }

    fn contains(self, child: Node) -> bool {
        unsafe { contains(self.0, child.0) != 0 }
    }

    fn call(self, method: &str) {
        unsafe { invoke(self.0, method.as_ptr(), method.len()) }
    }

    fn supports(self, method: &str) -> bool {
        unsafe { has_method(self.0, method.as_ptr(), method.len()) != 0 }
    }

    fn focus(self) {
        self.call("focus");
    }

    fn listen(self, event: &str, handler: Handler) {
        unsafe { listen(self.0, event.as_ptr(), event.len(), handler as u32) }
    }
}

fn id(name: &str) -> Node {
    DOCUMENT.find(&format!("#{name}"))
}

fn media(query: &str) -> Node {
    Node(unsafe { media_query(query.as_ptr(), query.len()) })
}

fn store(key: &str, value: &str) {
    unsafe { storage_set(key.as_ptr(), key.len(), value.as_ptr(), value.len()) }
}

const THEME_KEY: &str = "webapp_starter_theme";
const CHECKLIST_KEY: &str = "webapp_starter_checklist_v1";
const CHECKBOXES: &str = "#starter-checklist input[type='checkbox']";
const FOCUSABLE: &str = "a[href], button:not([disabled]), input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex=\"-1\"])";
const CLI: &str = "cargo run --locked -- mmx ";
const PROMPT_FILE: &str = "prompt.txt";

struct Theme {
    id: &'static str,
    label: &'static str,
    color: &'static str,
}

const THEMES: [Theme; 3] = [
    Theme {
        id: "midnight-gold",
        label: "Midnight Gold",
        color: "#090e1c",
    },
    Theme {
        id: "daylight-slate",
        label: "Daylight Slate",
        color: "#f8fafc",
    },
    Theme {
        id: "tokyo-night",
        label: "Tokyo Night",
        color: "#1a1b26",
    },
];

struct Modality {
    id: &'static str,
    model: &'static str,
    caveat: &'static str,
    arguments: &'static str,
    runs: &'static str,
}

// The command never embeds the typed prompt. Save UTF-8 prompt.txt separately,
// so punctuation, quotes, and line breaks reach the CLI without shell escaping.
const MODALITIES: [Modality; 7] = [
    Modality {
        id: "text",
        model: "MiniMax-M4",
        caveat: "Never combine --quiet with --output json on text chat.",
        arguments: "text --prompt-file prompt.txt",
        runs: "mmx text chat --model MiniMax-M4 --max-tokens 4096 --message user:<prompt.txt> --output json",
    },
    Modality {
        id: "image",
        model: "MiniMax-H3-Image",
        caveat: "Use --aspect-ratio and --out (not --aspect / --output); pass 1-16 --image refs for consistency.",
        arguments: "image --prompt-file prompt.txt --out asset.jpg",
        runs: "mmx image generate --model MiniMax-H3-Image --prompt <prompt.txt> --out asset.jpg --aspect-ratio 3:2 --area 2K --output-format jpg --quiet",
    },
    Modality {
        id: "video",
        model: "MiniMax-H3",
        caveat: "Check `mmx quota show` before video batches (4-15s clips, 768P/2K).",
        arguments: "video --prompt-file prompt.txt --out clip.mp4",
        runs: "mmx video generate --model MiniMax-H3 --prompt <prompt.txt> --duration 5 --resolution 768P --ratio 16:9 --download clip.mp4 --quiet",
    },
    Modality {
        id: "speech",
        model: "speech-2.8-hd",
        caveat: "On Windows, use speech_synthesize_direct() (t2a_v2 HTTPS) when exact voice_modify or zero truncation is required.",
        arguments: "speech --prompt-file prompt.txt --out narration.mp3",
        runs: "mmx speech synthesize --model speech-2.8-hd --text <prompt.txt> --voice English_expressive_narrator --format mp3 --out narration.mp3",
    },
    Modality {
        id: "asr",
        model: "asr-1.0",
        caveat: "Supports word-level timestamps via --response-format verbose_json --timestamp-level word.",
        arguments: "asr --input narration.mp3",
        runs: "mmx speech transcribe --model asr-1.0 --file narration.mp3 --response-format verbose_json --timestamp-level word",
    },
    Modality {
        id: "vision",
        model: "MiniMax-VLM",
        caveat: "Ideal for automated layout, contrast, and visual consistency QA.",
        arguments: "vision --input qa_screenshots/05_desktop_3pane.png --prompt-file prompt.txt",
        runs: "mmx vision describe --image qa_screenshots/05_desktop_3pane.png --prompt <prompt.txt> --output json --quiet",
    },
    Modality {
        id: "music",
        model: "music-3.0",
        caveat: "music-3.0 runs via WEBAPP_STARTER_MUSIC_API_URL (legacy music-2.6 and older are blocked).",
        arguments: "music --prompt-file prompt.txt",
        runs: "mmx.music_generate(prompt=<prompt.txt>) with music-3.0",
    },
];

#[derive(Clone, Copy)]
#[repr(u32)]
enum Handler {
    View = 1,
    Theme,
    CycleTheme,
    Sidebar,
    DrawerToggle,
    DrawerClose,
    HelpOpen,
    HelpClose,
    HelpBackdrop,
    HelpKey,
    HelpClosed,
    DrawerKey,
    TabKey,
    Layout,
    Modality,
    Prompt,
    CopyMmx,
    SavePrompt,
    CopyBootstrap,
    ChecklistReset,
    ChecklistChange,
    Keyboard,
    Diagnostics,
    ToastTimeout,
    MmxCopied,
    BootstrapCopied,
}

#[derive(Default)]
struct App {
    theme: usize,
    modality: usize,
    rail_collapsed: bool,
    drawer_open: bool,
    drawer_opener: Node,
    drawer_inerted: Vec<Node>,
    dialog_opener: Node,
    desktop_query: Node,
    motion_query: Node,
    toast_timer: u32,
}

impl App {
    fn start(&mut self) {
        self.desktop_query = media("(min-width: 1200px)");
        self.motion_query = media("(prefers-reduced-motion: reduce)");
        let boot_theme = DOCUMENT.related("documentElement").attr("data-theme");
        self.apply_theme(&boot_theme, false);
        self.hydrate_checklist();
        self.render_modality();
        self.update_diagnostics();
        self.wire_events();
        self.set_drawer(false, false);
        self.switch_view("workspace");
    }

    fn show_toast(&mut self, message: &str) {
        let toast = id("toast");
        toast.text(message);
        toast.hidden(false);
        if self.toast_timer != 0 {
            unsafe { cancel_timeout(self.toast_timer) };
        }
        self.toast_timer = unsafe { timeout(2400, Handler::ToastTimeout as u32) };
    }

    fn apply_theme(&mut self, name: &str, persist: bool) {
        self.theme = THEMES
            .iter()
            .position(|theme| theme.id == name)
            .unwrap_or(0);
        let theme = &THEMES[self.theme];
        DOCUMENT
            .related("documentElement")
            .set_attr("data-theme", theme.id);
        DOCUMENT
            .find("meta[name=\"theme-color\"]")
            .set_attr("content", theme.color);
        id("theme-label").text(theme.label);
        id("insp-theme").text(theme.id);
        for button in DOCUMENT.all("[data-set-theme]") {
            let active = button.attr("data-set-theme") == theme.id;
            button.class("is-active", active);
            button.aria("aria-pressed", active);
        }
        if persist {
            store(THEME_KEY, theme.id);
        }
    }

    fn cycle_theme(&mut self) {
        let next = &THEMES[(self.theme + 1) % THEMES.len()];
        self.apply_theme(next.id, true);
        self.show_toast(&format!("Theme: {}", next.label));
    }

    fn switch_view(&self, name: &str) {
        let mmx_enabled = DOCUMENT.related("documentElement").attr("data-mmx-enabled") != "false";
        let view = if name == "models" && !mmx_enabled {
            "workspace"
        } else {
            name
        };
        let panel_id = format!("view-{view}");
        if !id(&panel_id).present() {
            return;
        }
        for panel in DOCUMENT.all(".view-panel") {
            let active = panel.prop("id") == panel_id;
            panel.class("is-active", active);
            panel.hidden(!active);
        }
        for button in DOCUMENT.all("[data-view]") {
            let active = button.attr("data-view") == view;
            button.class("is-active", active);
            if button.attr("role") == "tab" {
                button.aria("aria-selected", active);
                button.set_attr("tabindex", if active { "0" } else { "-1" });
            } else if active {
                button.set_attr("aria-current", "page");
            } else {
                button.boolean("aria-current", false, true);
            }
        }
    }

    fn toggle_sidebar(&mut self) {
        self.rail_collapsed = !self.rail_collapsed;
        id("studio-shell").class("is-rail-collapsed", self.rail_collapsed);
        id("sidebar-toggle-btn").aria("aria-expanded", !self.rail_collapsed);
    }

    fn drawer_mode(&self) -> bool {
        !self.desktop_query.flag("matches")
    }

    fn set_drawer(&mut self, open: bool, restore: bool) {
        let inspector = id("right-inspector");
        if !inspector.present() {
            return;
        }
        let backdrop = id("drawer-backdrop");
        let was_open = self.drawer_open;
        self.drawer_open = open && self.drawer_mode();
        if self.drawer_open && !was_open {
            self.drawer_opener = DOCUMENT.related("activeElement");
        }
        inspector.class("is-open", self.drawer_open);
        backdrop.hidden(!self.drawer_open);
        id("inspector-toggle-btn").aria("aria-expanded", self.drawer_open);
        inspector.boolean("inert", self.drawer_mode() && !self.drawer_open, true);
        for node in self.drawer_inerted.drain(..) {
            node.boolean("inert", false, true);
        }
        if self.drawer_open {
            // Only the inspector and backdrop remain interactive. Preserve any
            // inert attributes that existed before opening the drawer.
            let body = DOCUMENT.related("body");
            let mut keep = inspector;
            while keep.present() && keep != body {
                let parent = keep.related("parentElement");
                for sibling in parent.all(":scope > *") {
                    if sibling != keep
                        && sibling != backdrop
                        && !sibling.has_attr("inert")
                        && !matches!(sibling.prop("tagName").as_str(), "SCRIPT" | "DIALOG")
                    {
                        sibling.boolean("inert", true, true);
                        self.drawer_inerted.push(sibling);
                    }
                }
                keep = parent;
            }
        }
        DOCUMENT
            .related("body")
            .class("has-drawer-open", self.drawer_open);
        if self.drawer_open && !was_open {
            id("inspector-close-btn").focus();
        } else if !self.drawer_open && was_open {
            let opener = std::mem::take(&mut self.drawer_opener);
            if restore {
                restore_focus(opener);
            }
        }
    }

    fn reconcile_layout(&mut self) {
        let focus_inside = id("right-inspector").contains(DOCUMENT.related("activeElement"));
        self.set_drawer(false, false);
        if focus_inside && self.drawer_mode() {
            restore_focus(id("inspector-toggle-btn"));
        }
    }

    fn set_help(&mut self, open: bool) {
        let dialog = id("shortcuts-modal");
        if !dialog.supports("showModal") {
            return;
        }
        if open && !dialog.flag("open") {
            self.dialog_opener = DOCUMENT.related("activeElement");
            dialog.call("showModal");
            id("shortcuts-close-btn").focus();
        } else if !open && dialog.flag("open") {
            dialog.call("close");
        }
    }

    fn help_closed(&mut self) {
        let opener = std::mem::take(&mut self.dialog_opener);
        let active = DOCUMENT.related("activeElement");
        // Native dialog close already restores focus where possible. Only
        // intervene if no valid new focus was assigned in the meantime.
        if !active.present()
            || active == DOCUMENT.related("body")
            || id("shortcuts-modal").contains(active)
        {
            restore_focus(opener);
        }
    }

    fn tab_key(&self, list: Node) {
        let key = EVENT.prop("key");
        if !matches!(key.as_str(), "ArrowRight" | "ArrowLeft" | "Home" | "End") {
            return;
        }
        let tabs: Vec<_> = list
            .all("[role=\"tab\"]")
            .into_iter()
            .filter(|tab| tab.visible())
            .collect();
        let active = DOCUMENT.related("activeElement");
        let Some(index) = tabs.iter().position(|tab| *tab == active) else {
            return;
        };
        let next = match key.as_str() {
            "Home" => 0,
            "End" => tabs.len() - 1,
            "ArrowRight" => (index + 1) % tabs.len(),
            _ => (index + tabs.len() - 1) % tabs.len(),
        };
        EVENT.call("preventDefault");
        self.switch_view(&tabs[next].attr("data-view"));
        tabs[next].focus();
    }

    fn render_modality(&self) {
        let spec = &MODALITIES[self.modality];
        id("sandbox-command").text(&format!("{CLI}{}\n# runs: {}", spec.arguments, spec.runs));
        id("save-prompt-btn").hidden(spec.id == "asr");
        id("sandbox-caveat").text(spec.caveat);
        id("insp-model").text(spec.model);
        for button in DOCUMENT.all("[data-modality]") {
            let active = button.attr("data-modality") == spec.id;
            button.class("is-active", active);
            button.aria("aria-pressed", active);
        }
    }

    fn update_checklist(&self) {
        let boxes = DOCUMENT.all(CHECKBOXES);
        let done = boxes.iter().filter(|node| node.flag("checked")).count();
        id("checklist-progress").text(&format!("{done} / {} done", boxes.len()));
        let entries: Vec<_> = boxes
            .iter()
            .map(|node| {
                format!(
                    "{}:{}",
                    json_quote(&node.attr("data-task-id")),
                    node.flag("checked")
                )
            })
            .collect();
        store(CHECKLIST_KEY, &format!("{{{}}}", entries.join(",")));
    }

    fn hydrate_checklist(&self) {
        for node in DOCUMENT.all(CHECKBOXES) {
            let task = node.attr("data-task-id");
            let checked = unsafe {
                storage_bool(
                    CHECKLIST_KEY.as_ptr(),
                    CHECKLIST_KEY.len(),
                    task.as_ptr(),
                    task.len(),
                ) != 0
            };
            if checked {
                node.boolean("checked", true, false);
            }
            node.listen("change", Handler::ChecklistChange);
        }
        self.update_checklist();
    }

    fn update_diagnostics(&self) {
        let width = WINDOW.number("innerWidth");
        let height = WINDOW.number("innerHeight");
        let breakpoint = match width {
            ..=767 => "Mobile",
            768..=1023 => "Tablet",
            1024..=1199 => "Tablet-L / Desktop",
            _ => "Desktop 3-Pane",
        };
        id("insp-viewport").text(&format!("{width} × {height} px"));
        id("insp-breakpoint").text(breakpoint);
        id("metric-breakpoint").text(breakpoint);
        id("insp-network").text(if WINDOW.related("navigator").flag("onLine") {
            "Online"
        } else {
            "Offline"
        });
        id("insp-motion").text(if self.motion_query.flag("matches") {
            "Reduced"
        } else {
            "Standard"
        });
    }

    fn save_prompt(&mut self) {
        let prompt = id("sandbox-prompt").prop("value");
        if prompt.trim().is_empty() {
            self.show_toast("Type a prompt first");
            return;
        }
        unsafe {
            download(
                prompt.as_ptr(),
                prompt.len(),
                PROMPT_FILE.as_ptr(),
                PROMPT_FILE.len(),
            )
        };
        self.show_toast("prompt.txt saved");
    }

    fn keyboard(&mut self) {
        if id("shortcuts-modal").flag("open") {
            return;
        }
        let key = EVENT.prop("key");
        if key == "Escape" {
            if self.drawer_open {
                self.set_drawer(false, true);
            } else {
                id("toast").hidden(true);
            }
            return;
        }
        if self.drawer_open && key != "?" {
            return;
        }
        let tag = EVENT.related("target").prop("tagName");
        if matches!(tag.as_str(), "INPUT" | "TEXTAREA" | "SELECT")
            || EVENT.flag("ctrlKey")
            || EVENT.flag("metaKey")
            || EVENT.flag("altKey")
        {
            return;
        }
        match key.as_str() {
            "1" => self.switch_view("workspace"),
            "2" => self.switch_view("models"),
            "3" => self.switch_view("offline"),
            "t" | "T" => self.cycle_theme(),
            "[" => self.toggle_sidebar(),
            "?" => self.set_help(true),
            _ => {}
        }
    }

    fn wire_events(&self) {
        for (selector, handler) in [
            ("[data-view]", Handler::View),
            ("[data-set-theme]", Handler::Theme),
            ("[data-modality]", Handler::Modality),
        ] {
            for node in DOCUMENT.all(selector) {
                node.listen("click", handler);
            }
        }
        for (element, handler) in [
            ("theme-toggle-btn", Handler::CycleTheme),
            ("sidebar-toggle-btn", Handler::Sidebar),
            ("inspector-toggle-btn", Handler::DrawerToggle),
            ("inspector-close-btn", Handler::DrawerClose),
            ("drawer-backdrop", Handler::DrawerClose),
            ("shortcuts-btn", Handler::HelpOpen),
            ("shortcuts-close-btn", Handler::HelpClose),
            ("shortcuts-modal", Handler::HelpBackdrop),
            ("copy-mmx-btn", Handler::CopyMmx),
            ("save-prompt-btn", Handler::SavePrompt),
            ("copy-bootstrap-btn", Handler::CopyBootstrap),
            ("reset-checklist-btn", Handler::ChecklistReset),
        ] {
            id(element).listen("click", handler);
        }
        id("shortcuts-modal").listen("keydown", Handler::HelpKey);
        id("shortcuts-modal").listen("close", Handler::HelpClosed);
        id("right-inspector").listen("keydown", Handler::DrawerKey);
        for list in DOCUMENT.all("[role=\"tablist\"]") {
            list.listen("keydown", Handler::TabKey);
        }
        self.desktop_query.listen("change", Handler::Layout);
        self.motion_query.listen("change", Handler::Diagnostics);
        id("sandbox-prompt").listen("input", Handler::Prompt);
        DOCUMENT.listen("keydown", Handler::Keyboard);
        for event in ["resize", "online", "offline"] {
            WINDOW.listen(event, Handler::Diagnostics);
        }
    }

    fn handle(&mut self, handler: u32, node: Node) {
        match handler {
            n if n == Handler::View as u32 => self.switch_view(&node.attr("data-view")),
            n if n == Handler::Theme as u32 => {
                self.apply_theme(&node.attr("data-set-theme"), true);
                self.show_toast(&format!("Theme: {}", THEMES[self.theme].label));
            }
            n if n == Handler::CycleTheme as u32 => self.cycle_theme(),
            n if n == Handler::Sidebar as u32 => self.toggle_sidebar(),
            n if n == Handler::DrawerToggle as u32 => self.set_drawer(!self.drawer_open, true),
            n if n == Handler::DrawerClose as u32 => self.set_drawer(false, true),
            n if n == Handler::HelpOpen as u32 => self.set_help(true),
            n if n == Handler::HelpClose as u32 => self.set_help(false),
            n if n == Handler::HelpBackdrop as u32 => {
                if EVENT.related("target") == node {
                    self.set_help(false);
                }
            }
            n if n == Handler::HelpKey as u32 => trap_tab(node),
            n if n == Handler::HelpClosed as u32 => self.help_closed(),
            n if n == Handler::DrawerKey as u32 => {
                if self.drawer_open {
                    trap_tab(node);
                }
            }
            n if n == Handler::TabKey as u32 => self.tab_key(node),
            n if n == Handler::Layout as u32 => self.reconcile_layout(),
            n if n == Handler::Modality as u32 => {
                let name = node.attr("data-modality");
                self.modality = MODALITIES
                    .iter()
                    .position(|spec| spec.id == name)
                    .unwrap_or(0);
                self.render_modality();
            }
            n if n == Handler::Prompt as u32 => self.render_modality(),
            n if n == Handler::CopyMmx as u32 => {
                copy(
                    &format!("{CLI}{}", MODALITIES[self.modality].arguments),
                    Handler::MmxCopied,
                );
            }
            n if n == Handler::SavePrompt as u32 => self.save_prompt(),
            n if n == Handler::CopyBootstrap as u32 => {
                copy(
                    "cargo run --locked -- bootstrap --name \"My Studio\" --slug my-studio --dest ../my-studio",
                    Handler::BootstrapCopied,
                );
            }
            n if n == Handler::ChecklistReset as u32 => {
                for node in DOCUMENT.all(CHECKBOXES) {
                    node.boolean("checked", false, false);
                }
                self.update_checklist();
                self.show_toast("Checklist reset");
            }
            n if n == Handler::ChecklistChange as u32 => self.update_checklist(),
            n if n == Handler::Keyboard as u32 => self.keyboard(),
            n if n == Handler::Diagnostics as u32 => self.update_diagnostics(),
            n if n == Handler::ToastTimeout as u32 => {
                id("toast").hidden(true);
                self.toast_timer = 0;
            }
            n if n == Handler::MmxCopied as u32 => {
                self.show_toast(if node.present() {
                    "MiniMax command copied"
                } else {
                    "MiniMax command ready to copy"
                });
            }
            n if n == Handler::BootstrapCopied as u32 => {
                self.show_toast(if node.present() {
                    "Bootstrap command copied"
                } else {
                    "Bootstrap command ready to copy"
                });
            }
            _ => {}
        }
    }
}

fn copy(text: &str, handler: Handler) {
    unsafe { clipboard(text.as_ptr(), text.len(), handler as u32) };
}

fn restore_focus(opener: Node) {
    if opener.visible() {
        opener.focus();
    } else {
        id("main-workspace").focus();
    }
}

fn trap_tab(container: Node) {
    if EVENT.prop("key") != "Tab" {
        return;
    }
    let items: Vec<_> = container
        .all(FOCUSABLE)
        .into_iter()
        .filter(|node| node.visible())
        .collect();
    let Some(&first) = items.first() else {
        EVENT.call("preventDefault");
        return;
    };
    let last = *items.last().unwrap();
    let active = DOCUMENT.related("activeElement");
    let outside = !container.contains(active);
    if EVENT.flag("shiftKey") && (active == first || outside) {
        EVENT.call("preventDefault");
        last.focus();
    } else if !EVENT.flag("shiftKey") && (active == last || outside) {
        EVENT.call("preventDefault");
        first.focus();
    }
}

fn json_quote(text: &str) -> String {
    let mut result = String::from("\"");
    for character in text.chars() {
        match character {
            '"' => result.push_str("\\\""),
            '\\' => result.push_str("\\\\"),
            c if c <= '\u{001f}' => result.push_str(&format!("\\u{:04x}", c as u32)),
            c => result.push(c),
        }
    }
    result.push('"');
    result
}

thread_local! {
    static APP: RefCell<App> = RefCell::new(App::default());
}

#[unsafe(no_mangle)]
pub extern "C" fn start() {
    APP.with(|app| app.borrow_mut().start());
}

#[unsafe(no_mangle)]
pub extern "C" fn dispatch(handler: u32, node: u32) {
    APP.with(|app| app.borrow_mut().handle(handler, Node(node)));
}
