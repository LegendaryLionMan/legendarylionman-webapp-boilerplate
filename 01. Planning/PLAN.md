# Project plan

Build from the last 1.x release in the same repository. Establish a repeatable comparison with the previous implementation before removing its runtime.

1. Prove an interaction works from both the loopback server and a self-contained HTML file.
2. Share the WebAssembly build step across the example and the IA Leilões pilot. Keep the pilot's data schema, maps, private exports and CLI independent.
3. Exercise generation, updates and delivery with different site layouts. Keep MiniMax optional and all nine skills local.
4. Check Windows and Linux builds, browser behavior, security and distribution. Publish the template first, then validate the pilot against the published revision.
5. Evaluate other projects separately. A new major version does not authorize bulk upgrades.

See [acceptance criteria](../00.%20Requirements/REQUIREMENTS.md) and [test evidence](../03.%20Testing/TESTING.md).
