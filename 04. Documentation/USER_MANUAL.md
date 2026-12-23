# User manual

## Preview a project

Install stable Rust and run `rustup target add wasm32-unknown-unknown` for interactive projects. From the project root run `cargo run --locked -- doctor --strict`, then `cargo run --locked -- dev`. Visit http://127.0.0.1:8765/ and press Ctrl+C in the terminal to stop. Use `--port 9000` if needed.

The example studio uses 1, 2 and 3 to switch views, T to change theme, [ to toggle navigation, ? for help and Escape to dismiss overlays. Projects choose their own shortcuts and layout.

## Deliver the result

- Run `cargo run --locked -- build --format html`. Send the standalone HTML from dist/. Double-click it to open it without a network or toolchain.
- Run `cargo run --locked -- build --format pwa`. Publish the contents of dist/pwa/ on HTTPS and use the browser's install command. Test locally with `cargo run --locked -- serve --pwa` on a separate port.
- Run `cargo run --locked --release -- build --format native`. Start the executable on the same operating system and open the local address it prints.

## Optional MiniMax integration

Run `cargo run --locked -- models` and `cargo run --locked -- doctor --require-mmx` to check the client. Preview a request with `cargo run --locked -- mmx text --prompt-file prompt.txt --dry-run`. Removing the dry-run flag sends content to the service and may incur costs. Use [the local MiniMax guide](../.agents/skills/webapp-mmx-multimodal/SKILL.md) before live calls.
