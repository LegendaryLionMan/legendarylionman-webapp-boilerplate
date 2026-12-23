# Technical design

The CLI discovers webapp.toml from the current directory or its ancestors. Each project chooses the site folder, HTML entries, optional Rust source and bridge, layout checks and formats. Use project-relative paths and keep secrets outside the public directory.

## Browser boundary

The Rust module exports startup and dispatch functions. The browser bridge supplies DOM, storage, focus, clipboard and download APIs. A synchronous theme bootstrap prevents a flash before styles load. The [shared compiler](../src/wasm.rs) validates the WebAssembly header and requires exactly one insertion marker. The starter injects base64 into app.js. Consumers can use their own byte representation.

## Packaging and updates

The builder gathers local assets, rejects symlinks and embeds styles, scripts and referenced images in each HTML export. Use ordinary local stylesheet links, quoted resource paths and classic scripts. Avoid remote resources, dynamic imports, srcset and CSS imports in single-file exports. Browser QA records requests with networking disabled.

The PWA uses a scoped service worker and a cache revision derived from the compiled assets. Rebuild and deploy the directory together. The native executable carries a length-delimited asset archive and serves it on loopback. A project's private database and API stay separate from the shared static server.

The development command recompiles browser Rust when its source tree changes. Reload the page after editing HTML or CSS. Restart after configuration or native Rust changes. See [the module map](../02.%20Implementation/MODULES.md).
