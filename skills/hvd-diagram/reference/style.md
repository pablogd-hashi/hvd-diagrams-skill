# HVD diagram style

The approved style for HashiCorp Validated Pattern (HVP) and Validated Design (HVD) figures. It follows the published HVD figures and the agent-boundary diagram in the HashiCorp blog post "HCP Terraform is the control plane for AI-driven infrastructure". Pablo approved it on 2026-11-26 after rejecting two earlier styles (text-heavy stage columns, and sparse cards) as generic.

## Content rules

These matter more than the geometry. Most rejected drafts broke one of them.

- The figure shows the system: the real components and how a change or request moves between them. It is not a list of facts and it does not repeat the prose.
- Labels are one to three words, mostly nouns, in the document's own terms. Use the document's names ("Sandbox workspace", "Approver", "CI checks"), not paraphrases.
- Verbs go only on connectors, and only as a short verb or identifier: `git push`, `pull request`, `merge`, `approve`, `confirm`, `commit SHA`, `short-lived credentials`.
- No sublines, descriptions, sentences, or callouts inside the figure. The numbered list after the figure explains each step.
- If the document has a numbered list after the figure, every list item gets a black badge with its number on the element it describes. Draw a step only if the list describes it. Two elements may share a number.
- One figure per numbered list. If a list has more than about 10 steps, the section probably needs two figures.
- Do not invent components the document does not name. If the figure needs one, ask.

## Layout rules

- Read left to right. Use column headers when the figure has clear stages or systems (Review, VCS, HCP Terraform or Terraform Enterprise, Cloud accounts).
- When agent work and human-governed work share a figure, separate them with the agent-boundary divider: a dashed horizontal rule across the figure with the two workflow names at its right end, one above and one below.
- Security boundaries from the document are dashed grey rectangles with the label on the top border.
- Canvas 1600 px wide. Height fits the content (typically 450 for one row band, 520 to 920 for two bands).
- Keep connectors orthogonal (horizontal and vertical segments). Use a shared vertical "bus" when several sources feed one target.
- Leave at least 40 px between a tile caption and the next element, and 24 px between parallel connectors.

## Vocabulary

| Element | Spec type | Drawing | Use |
|---|---|---|---|
| Column header | `header` | 2 px rule, 17 px Inter Medium label under it | Stages or systems |
| Icon tile | `tile` | 48 px square, 1.2 px `#C2C5CB` border, 3 px radius, 24 px Flight icon, 14.5 px caption under it | People, agents, branches, accounts, files, services |
| Stacked tile | `tile` + `stacked: true` | Two offset tiles behind the main tile | Parallel instances, such as subagents |
| Container | `container` | Grey outline, 34 px icon tile on the top-left corner, label on the top border | Git provider, a command, a folder, a cluster |
| HCP Terraform zone | `zone` | Lavender fill `#F5EFFC`, purple border `#9F70D8`, purple Terraform tile on the corner, purple label | HCP Terraform or Terraform Enterprise projects and organizations |
| Workspace | `box` | Solid purple `#7B42BC`, white 15 px label | Workspaces, Stacks |
| Terminal outcome | `box` + `fill: black` | Solid black, white label | The result of a flow, such as a pull request |
| Pipeline | `cells` | Cells separated by purple rules | Plan, policy, run tasks, apply; any ordered stages |
| Connector | `conn` | 1.5 px `#3B3D45`, open circle at the start, filled arrowhead at the end | Flow of a change, a request, or data |
| Review connector | `conn` + `dotted: true` | Dotted 2/4, same ends | Merges, reviews, approvals, writes to disk, async steps |
| Badge | `badge`, or `badge:` on a tile | 20 px black circle, white 12 px bold number | Step numbers from the numbered list |
| Security boundary | `boundary` | Dashed 7/5 grey rectangle, label on the top border | Agent execution boundary, network or account boundary |
| Agent boundary | `divider` | Dashed 8/6 grey rule across the figure, workflow names at the right end | Agent side and human side |
| Footer note | `footer` | Thin rule, muted 14.5 px text | The question a column answers (audit-style figures) |
| Free text | `text` | Muted 14 px | Rare: file names under a container, one repeat note |

Fonts: Inter for all labels. JetBrains Mono (`mono: true`) only for identifiers such as `session ID`, `commit SHA`, `terraform apply`.

Color has meaning. Purple means an HCP Terraform or Terraform Enterprise feature. Black and grey are everything else. The Terraform logo on a zone corner is the only colored product logo. Other HashiCorp products (Vault, Consul, Nomad, Boundary, Packer, Waypoint) appear as monochrome tiles or as the corner icon of a grey container. Do not invent product color zones for them: the approved style has none, so ask first if a figure seems to need one.

## Icons

Icons come from `@hashicorp/flight-icons` 5.3.0 (MPL-2.0), the Helios design system icon set. All 676 24 px icons are bundled. Search with `hvd_diagram.py icons <word>`. Use the monochrome name (`vault`, not `vault-color`) on tiles.

| Concept | Icon |
|---|---|
| Person, requester, operator | `user` |
| Team, reviewers | `users` |
| Approver | `user-check` (or `user`) |
| AI agent, subagent | `robot` |
| MCP server, plugin, integration | `plug` |
| Git provider | `git` (container corner) |
| Branch | `git-branch` |
| Repository | `git-repo` |
| Pull request | `git-pull-request` |
| Commit | `git-commit` |
| CI checks, validation | `check-circle` |
| Cloud account | `cloud` (or `aws`, `azure`, `gcp` when the document names the provider) |
| Kubernetes cluster | `kubernetes` |
| Vault, Consul, Nomad, Boundary, Packer, Waypoint, HCP | `vault`, `consul`, `nomad`, `boundary`, `packer`, `waypoint`, `hcp` |
| Identity provider | `okta`, `identity-user`, or `key` |
| Secret, credential | `key` |
| Policy | `shield-check` |
| Database | `database` |
| Server, VM | `server` |
| File, spec, report | `file-text` |
| Folder | `folder` |
| Command, CLI | `terminal-screen` |
| Code | `code` |
| Audit log, history | `history` |
| Metrics | `bar-chart` |
| Test, sandbox run | `beaker` |
| Network | `network` |
| API | `api` |

## Palette

| Token | Light | Dark | Use |
|---|---|---|---|
| `bg` | `#FFFFFF` | `#15181E` | Background |
| `text` | `#000000` | `#EFEFF1` | Labels, captions |
| `muted` | `#656A76` | `#A3A7B0` | Boundary labels, notes |
| `rule` | `#000000` | `#EFEFF1` | Column header rules |
| `tile` / `tilestroke` | `#FFFFFF` / `#C2C5CB` | `#1B1F26` / `#4C515C` | Icon tiles |
| `line` | `#3B3D45` | `#C2C5CB` | Connectors |
| `container` | `#C2C5CB` | `#4C515C` | Container outlines |
| `lav` / `lavstroke` | `#F5EFFC` / `#9F70D8` | `#211A2E` / `#8A5BC4` | HCP Terraform zone |
| `purple` | `#7B42BC` | `#7B42BC` | Workspaces, Terraform tile |
| `purpletext` | `#7B42BC` | `#A067DA` | Zone labels |
| `cell` / `cellstroke` | `#FFFFFF` / `#9F70D8` | `#1B1F26` / `#8A5BC4` | Pipeline cells |
| `badge` / `badgetext` | `#000000` / `#FFFFFF` | `#EFEFF1` / `#15181E` | Step badges |
| `boundary` | `#656A76` | `#A3A7B0` | Dashed boundaries and the agent divider |
| `black` | `#000000` | `#000000` | Terminal outcome box |

## Self-review checklist

Run this against the PNG preview before delivering.

1. Every label is one to three words in the document's terms. No sentences.
2. Every numbered step in the document has exactly one badge (or a shared badge for one step drawn twice), and no badge lacks a step.
3. Purple appears only on HCP Terraform or Terraform Enterprise features.
4. The flow reads left to right, and the agent side is below the divider when there is one.
5. No connector crosses a label or runs through a tile. `hvd_diagram.py` reports both; zero layout warnings is the bar.
6. Nothing touches the canvas edge. Keep 30 px margins.
7. The dark variant is readable: check the dark PNG too.
