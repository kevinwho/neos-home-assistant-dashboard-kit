# Running this kit with Hermes Agent

This fork adapts the [NEOs Home Assistant Dashboard Kit](https://github.com/distinctperspective/neos-home-assistant-dashboard-kit)
for **Hermes Agent** as the driving agent. The 12 skills themselves are upstream-faithful markdown playbooks —
they need no rewrite. Everything that was Claude Code-specific is collected here, plus a one-line banner in the
files that mention Claude Code commands. The fork still works with Claude Code too (the `.claude-plugin/`
manifest and `templates/CLAUDE.md` are untouched), so you can drive with either agent from this one repo.

Upstream sync: `git remote add upstream https://github.com/distinctperspective/neos-home-assistant-dashboard-kit.git`
(already configured). Fork-local additions to preserve on pull: this file, `scripts/hermes_install.py`, banners.

## Execution topology (this house, verified 2026-12-23)

| Piece | Where | State |
|---|---|---|
| Hermes Agent | Windows box (`C:\Users\kevin\repos\neos-home-assistant-dashboard-kit` = this clone) | running |
| Home Assistant | HAOS VM on pve01, `http://192.168.1.100:8123` (tailnet `100.94.19.104:8123`) | ~2026.12.x — matches the kit's tested env (2026.12.2/HAOS 18.4) |
| Build machine (Apple surfaces) | MacBook Air, macOS 27.3 arm64, reached via Hermes `device="user"` tools | git 2.54 ✓, node v22 ✓, **Xcode CLT ✓**; Xcode.app only for iOS/tvOS/watch builds |
| GitHub | `gh` CLI authenticated as `kevinwho`, HTTPS protocol | clone/push works; repo identity set locally |
| Backups | HA nightly → PBS (CT109) | **PBS runs on the same pve01 box as the HA VM** — the kit's off-machine gate wants more: take a manual full backup (and/or the Google Drive add-on) before building |

## Channel to Home Assistant — pick one

### 1. Native REST/WS with a long-lived access token (default — proven)

No MCP needed. Hermes already has a working pattern (skill `home-assistant-api-probe`):

- Token: 1Password `op://KJ/yx4ljj2xf73ulhvwiyz6udlufm/credential` (vault KJ). Read it in-memory
  (`op read` with `OP_SERVICE_ACCOUNT_TOKEN` from the Hermes `.env`); never echo it into a transcript, file, or commit.
- REST: `GET /api/` (401 = up), services via `/api/services` (returns a **list** on this version — parse defensively).
- WebSocket: `/api/websocket` → `auth_required` → `auth` with the LLAT → call any command
  (`config/entity_registry/list`, `config/area_registry/list`, `config/device_registry/list`,
  `config_entries/get`, `homeassistant/*`, custom-integration commands like `neonplan3d/building/save`).
- Proven inventory scale on this instance (2026-12-23): 19 areas, 131 devices, 1168 entities, 75 domains.
  That covers everything `start-here`'s read-only inventory needs. The kit's own inventory pipeline is
  agent-agnostic and works as-is (verified 2026-12-23): `skills/start-here/scripts/collect.sh url
  ws://192.168.1.100:8123/api/websocket` with the LLAT in the `HA_TOKEN` environment variable (get/list-only WS
  commands via `ha-backend/scripts/ha_ws.py`; writes `~/.ha-dashboard-kit/inventory.raw.jsonl`), then
  `analyze.py` (local-only; catalog.json rules → `report.md` + draft `config.local.yaml`) and `drift_check.py`
  (reads app sources only). **No ha-mcp needed for any of the three.**

### 2. ha-mcp as a Hermes MCP server (optional — the kit's exact tool surface)

If you want the kit's ~90 curated tools as first-class agent tools:

1. On HA: Marketplace → **HA-MCP** → Install (add-on; HAOS ✓), then Add Integration → **HA-MCP Server**
   (admin-only sidebar panel + `private_<secret>` URL). Create a **dedicated local-only admin person** for it.
2. In Hermes: `manage_connections(action='install', …)` with the HTTP MCP URL
   `http://<ha-ip>:<port>/private_<secret>`. The URL **is a password** — it lives in Hermes' MCP config,
   which is outside every repo (kit security rule satisfied). Never commit it.
3. Local network only — no port-forwards. Remote access: tailnet (already on this house's routers) or Nabu Casa.

Kit rule "run one server": one of the two channels above, per assistant runtime. Don't also add a second MCP
server against the same HA for the same agent.

## Mockups — replaces Google Stitch / Claude Code artifacts

The mockup-first gate is unchanged (design-language skill: *no visible screen gets built before an approved
mockup*). Only the tool changes:

- Write a self-contained **HTML mockup** using the app's real colors, fonts and components.
- Show it beside the chat with `desktop_preview(action='open', url='/abs/path.html')` (or inline via
  `::preview{file="…"}` in a reply). The `lavish` skill covers styled plans/tables/diagrams.
- Wait for Kevin's OK, exactly as the kit requires. Google Stitch remains available to Kevin manually in a
  browser if he prefers it; nothing in the skills depends on an agent driving it.

## Installing the skills into Hermes

```
python scripts/hermes_install.py --dry-run start-here ha-backend design-language
python scripts/hermes_install.py start-here ha-backend design-language   # installs
python scripts/hermes_install.py --all                                    # everything
```

- Copies each skill (SKILL.md + `references/` + `scripts/`) to
  `C:\Users\kevin\AppData\Local\hermes\skills\neos-kit\<name>\` and rewrites the frontmatter `description:`
  to Hermes' ≤60-char "Use when …" format. Bodies are untouched.
- Installed skills show up under the `neos-kit` category in Hermes' skill list (new session / gateway reload
  to refresh the index).
- Working rules template: copy `templates/CLAUDE.md` into the app project as `CLAUDE.md` **or** `AGENTS.md` —
  Hermes auto-loads both as project context. Content is agent-agnostic; no edits needed for the swap.
- Inventory output stays at `~/.ha-dashboard-kit/` → on this Windows agent: `C:\Users\kevin\.ha-dashboard-kit\`
  (outside every repo, per the kit's privacy rule).

## Per-file adaptation map (where Claude Code appears → Hermes equivalent)

| File | Claude-isms | Hermes equivalent |
|---|---|---|
| `README.md` "Getting started" | `/plugin marketplace add` + `/plugin install` | `scripts/hermes_install.py` (skills) + `manage_connections` (ha-mcp, optional) |
| `README.md` + `skills/start-here/references/mcp-setup.md` | `claude mcp add --transport http -s user …` | Native LLAT channel (§1, default) or Hermes MCP install (§2); URL = password, kept out of git either way |
| `skills/start-here/references/prerequisites.md` | "Expo plugin for Claude Code", long-agentic-session plan | Expo CLI via node/npx directly; Hermes sessions are long-running by default |
| `skills/start-here/SKILL.md` inventory step | ha-mcp tool calls | WS registry calls (§1) — pattern proven on this instance |
| `skills/design-language/**`, mockup banners in apple/expo/watch SKILL.mds | "Google Stitch or a Claude Code artifact" | Preview-pane HTML mockups (§ above) |
| `skills/verify-on-device/**` | Claude Code device loop | Hermes drives the Mac via `device="user"` terminal (build/sim) + Kevin tests physical devices |
| `skills/cameras-protect/**` | UniFi Protect specific | **This house runs Frigate + go2rtc** — adapt the skill or skip; test face recognition with a photo either way |
| `skills/tesla/**` | Tesla Fleet integration | This house uses `tesla_custom` (Model Y) — wire the same concepts to the existing integration's entities |
| `skills/garage-auto-open/**` | one house's distances/windows | re-measure for 6213 Colonial Garden; the method carries, the numbers don't |
| `.claude-plugin/`, `templates/CLAUDE.md`, `CHANGELOG.md` | — | left untouched (Claude Code path still works; CLAUDE.md is valid Hermes context) |

## Privacy note (carries over, different vendor)

The kit's warning "what Claude reads is sent to Anthropic" becomes: what Hermes reads goes to **whichever model
serves the session** — on this house that's a local model (LAN-only) unless work is explicitly offloaded to a
free cloud lane (see the `free-lane-offload` skill's privacy rules). The inventory file (`~/.ha-dashboard-kit/`,
mode 700, outside repos) is unchanged: it lists people, devices and places and never leaves the machine.

## Safety rules (unchanged, verbatim from upstream)

- HA decides; apps display and control. Backup → check → reload for any HA YAML change.
- Never press real controls (locks, garage, alarms) to test — simulate or test with a willing household member.
- Mockups before building. Drift check after building. Trim the bloat last.
