/* Generic browser host for the Rust/WebAssembly application in web/app.rs. */
(function () {
  "use strict";

  const encoded = "__WEBAPP_WASM_BASE64__";
  const decoder = new TextDecoder();
  const encoder = new TextEncoder();
  const refs = [null, document, window];
  const handles = new Map([[document, 1], [window, 2]]);
  let currentEvent = null;
  let app;

  // Handle 3 is reserved for the event currently being dispatched.
  refs.push(null);
  function node(handle) {
    return handle === 3 ? currentEvent : refs[handle];
  }
  function ref(value) {
    if (!value) return 0;
    if (!handles.has(value)) {
      handles.set(value, refs.length);
      refs.push(value);
    }
    return handles.get(value);
  }
  function read(ptr, len) {
    return decoder.decode(new Uint8Array(app.memory.buffer, ptr, len));
  }
  function write(value, ptr, cap) {
    const bytes = encoder.encode(value == null ? "" : String(value));
    if (cap >= bytes.length && bytes.length) {
      new Uint8Array(app.memory.buffer, ptr, bytes.length).set(bytes);
    }
    return bytes.length;
  }
  function dispatch(handler, handle, event) {
    const previous = currentEvent;
    currentEvent = event;
    try {
      app.dispatch(handler, handle);
    } finally {
      currentEvent = previous;
    }
  }

  const browser = {
    select(handle, ptr, len, index) {
      const results = node(handle)?.querySelectorAll(read(ptr, len));
      return index < 0 ? (results?.length || 0) : ref(results?.[index]);
    },
    get_string(handle, ptr, len, attr, out, cap) {
      const target = node(handle);
      const key = read(ptr, len);
      return write(attr ? target?.getAttribute(key) : target?.[key], out, cap);
    },
    get_number(handle, ptr, len) {
      return Number(node(handle)?.[read(ptr, len)]) || 0;
    },
    get_ref(handle, ptr, len) {
      return ref(node(handle)?.[read(ptr, len)]);
    },
    set_string(handle, key, keyLen, value, valueLen, attr) {
      const target = node(handle);
      if (!target) return;
      const name = read(key, keyLen);
      const text = read(value, valueLen);
      if (attr) target.setAttribute(name, text);
      else target[name] = text;
    },
    set_bool(handle, ptr, len, value, attr) {
      const target = node(handle);
      if (!target) return;
      const name = read(ptr, len);
      if (attr) target.toggleAttribute(name, Boolean(value));
      else target[name] = Boolean(value);
    },
    has_attr(handle, ptr, len) {
      return Number(node(handle)?.hasAttribute(read(ptr, len)));
    },
    toggle_class(handle, ptr, len, active) {
      node(handle)?.classList.toggle(read(ptr, len), Boolean(active));
    },
    contains(handle, child) {
      return Boolean(node(handle)?.contains(node(child)));
    },
    visible(handle) {
      const target = node(handle);
      return Boolean(target?.isConnected && target.getClientRects().length && !target.closest("[inert]"));
    },
    invoke(handle, ptr, len) {
      const target = node(handle);
      const method = read(ptr, len);
      if (typeof target?.[method] === "function") target[method]();
    },
    has_method(handle, ptr, len) {
      return typeof node(handle)?.[read(ptr, len)] === "function";
    },
    media_query(ptr, len) {
      return ref(window.matchMedia?.(read(ptr, len)));
    },
    listen(handle, ptr, len, handler) {
      const target = node(handle);
      const event = read(ptr, len);
      const listener = ev => dispatch(handler, handle, ev);
      if (target?.addEventListener) target.addEventListener(event, listener);
      else if (target?.addListener && event === "change") target.addListener(listener);
    },
    storage_bool(key, keyLen, field, fieldLen) {
      try {
        const value = JSON.parse(localStorage.getItem(read(key, keyLen)) || "{}");
        return value?.[read(field, fieldLen)] === true;
      } catch (_err) {
        return false;
      }
    },
    storage_set(key, keyLen, value, valueLen) {
      try {
        localStorage.setItem(read(key, keyLen), read(value, valueLen));
      } catch (_err) {
        // Storage can be restricted when opened in sandboxed viewers.
      }
    },
    timeout(ms, handler) {
      return window.setTimeout(() => dispatch(handler, 0, null), ms);
    },
    cancel_timeout(timer) {
      window.clearTimeout(timer);
    },
    clipboard(ptr, len, handler) {
      const text = read(ptr, len);
      // Dispatch asynchronously even on unavailable clipboard APIs.
      let result;
      try {
        result = navigator.clipboard?.writeText(text);
      } catch (error) {
        result = Promise.reject(error);
      }
      Promise.resolve(result).then(
        () => dispatch(handler, result ? 1 : 0, null),
        () => dispatch(handler, 0, null)
      );
    },
    download(ptr, len, filename, filenameLen) {
      const blob = new Blob([read(ptr, len)], { type: "text/plain;charset=utf-8" });
      const link = document.createElement("a");
      const url = URL.createObjectURL(blob);
      link.href = url;
      link.download = read(filename, filenameLen);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    }
  };

  const bytes = Uint8Array.from(atob(encoded), character => character.charCodeAt(0));
  const module = new WebAssembly.Module(bytes);
  app = new WebAssembly.Instance(module, { browser }).exports;
  app.start();
})();
