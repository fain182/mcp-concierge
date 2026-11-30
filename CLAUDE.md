# CLAUDE.md

This file provides guidance to Claude Code when working with code in this repository.

## What this is

A small Python library that serves a human-readable setup page when someone opens a remote MCP server's URL in a browser, instead of the blank page that never finishes loading (the browser hangs on the SSE stream). The reader picks their assistant (Claude, ChatGPT, …), follows only that client's steps to add the server as a connector, then clicks Done to see how to try it.

The reason it exists: a non-technical person given an MCP server URL tends to open it in a browser, see nothing, and give up.

**Status: public repo (`fain182/mcp-concierge`), MIT license, published on PyPI as `mcp-concierge` (0.2.0 is tagged `v0.2.0`).** Don't publish a release, change visibility or change the license without being asked.

## Commands

- `make install-dev` — `uv sync` (dev group: pytest, mcp, uvicorn)
- `make test` — full suite
- `make run` — example MCP server with the page at http://127.0.0.1:8765/mcp

## Design decisions (and why)

- **Separate package, not a feature of the MCP SDK.** The instructions are most of the value, and they go stale fast (menus and plans change). They need their own release cadence, and one central place that keeps them updated is better than every MCP server author copying and forgetting them. A hook in the SDK alone would leave each author to write the instructions.
- **Instructions are data, not code.** One TOML file per client in `mcp_concierge/clients/`, with steps, a note and a `verified` date that the page shows. Updating a client must be a change to its file only, so outside contributors can do it. An optional `<client>.svg` next to the TOML is shown in the client's button: single-color (it takes `currentColor`), 24×24 viewBox, `aria-hidden`, no `<title>`. `tests/test_page.py::TestClientData` enforces that every client has steps, a note and a date. Clients are ordered by file name; none is selected until the reader picks one. After them comes **Other**, generic steps from the `[other]` table in `texts.toml`: always last, with no `verified` date because it names no specific menu. Prefer it to a dedicated client that most readers can't use (e.g. Gemini's custom apps are US-only as of 2026-09-30).
- **Step strings are trusted HTML** (they may contain `<b>`, `<a>`), owned by this package. `{name}` inside them is replaced by the escaped server name, `{install}` by the client's install button (needs `install_url` and `install_label`), `{copy}` by a box to copy the address, `{screenshot:file.webp}` by that image from `clients/<client>/`, embedded as a data URI (WebP only; crop to the relevant part, and never show a real server address or the owner's chats), and `{auth}` by the client's `[auth]` text, `none` or `oauth` depending on `SetupPage(..., oauth=...)`: every client must have both (either may be empty). The OAuth texts were not checked on a real account. The server name and examples come from the caller and are always escaped.
- **Browser vs MCP client detection:** the Streamable HTTP spec (modelcontextprotocol.io, transports) requires clients to list `text/event-stream` in the `Accept` header of their GETs. A GET on the MCP path without it gets the page; everything else (POST, SSE GET, other paths) goes to the wrapped app. Keep this rule — a looser one could break real clients.
- **The URL is read in the browser (`location.href`), not built server-side.** Behind a hosting proxy the server sees `http` and internal hosts; the address bar is always right. It also means the MCP secret path is never written into the HTML by the server. Install links (`install_url` with `{name}` and `{url}`) are filled in the browser for the same reason.
- **`noindex` (meta tag + `X-Robots-Tag` header), not robots.txt.** Servers often protect the endpoint with a secret path: a `Disallow` would publish it, and `Disallow: /` stops crawlers from reading the page and therefore the `noindex`, while the URL can still be indexed if linked somewhere.
- **No dependencies.** The core is a pure function producing bytes plus a 20-line ASGI wrapper; it works with the MCP Python SDK's `streamable_http_app()`, FastMCP or any Starlette/ASGI app.

## Known uncertainties

- **ChatGPT steps** were checked on a real Free account on 2026-11-30 with a server without authentication: chatgpt.com/plugins → Add → Add custom MCP server, then Create as a plugin, Connect, and `@` in a new chat. No Developer Mode (removed around October 2026). Free accepted two custom servers. OpenAI's help article (help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt) still says full MCP is for Business and Enterprise/Edu, web only; that and the OAuth path were not checked. ChatGPT has no documented prefilled install link.
- **Claude steps** use the install link documented at claude.com/docs/connectors/building/directory-vs-custom (`?modal=add-custom-connector&connectorName=…&connectorUrl=…`). Checked on a real Max account on 2026-11-30 with a server without authentication: a signed-out reader is sent to sign in and then sees the dialog; the dialog is prefilled with a warning that the values come from a link; Continue leads to Authentication with the right option marked Detected; Add opens the connector page, where Connect connects it; it is then on in new chats. The OAuth path and the one-connector limit on Free (claude.com/docs/connectors/custom/remote-mcp) were not checked.

## Possible next steps

- More clients: Claude Code (a `claude mcp add --transport http <name> <url>` command to copy), Cursor, VS Code. Some have one-click install links: verify each one before adding it.
- Multiple languages, picked from the browser's `Accept-Language`. The page is English-only for now.
- A periodic check that flags clients whose `verified` date is older than N months.

## Conventions

- Code, identifiers, comments, commit messages and README in English (the package is meant to go public).
- Comments explain a current constraint, not history.
