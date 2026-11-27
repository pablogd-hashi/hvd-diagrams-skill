# hvd-diagram skill

An agent skill that draws HashiCorp Validated Design (HVD) and Validated Pattern (HVP) figures in the approved HVD style. It writes Figma-ready SVG and editable draw.io files, light and dark, from one YAML spec per figure, so the Figma and draw.io versions cannot drift apart.

See [Examples](#examples) for what it produces. Usage, inside Claude Code:

```text
/hvd-diagram [figma|drawio|both] [light|dark|both] <document and section, or a brief>
```

The skill's own documentation is in [`skills/hvd-diagram/README.md`](skills/hvd-diagram/README.md) and [`skills/hvd-diagram/SKILL.md`](skills/hvd-diagram/SKILL.md).

## Examples

Each example is a YAML spec in [`skills/hvd-diagram/examples/`](skills/hvd-diagram/examples/) with its rendered PNG next to it. The skill reads the closest spec before it lays out a new figure; the PNG shows what that spec produces.

**Agent governance architecture** (approved, Terraform AI HVP)

![Agent governance architecture](skills/hvd-diagram/examples/agent-governance-architecture.png)

**Agent change audit evidence** (approved, Terraform AI HVP)

![Agent change audit evidence](skills/hvd-diagram/examples/agent-change-audit-evidence.png)

**Spec-driven workflow with an approval gate** (approved, Terraform AI HVP)

![Spec-driven workflow approval gate](skills/hvd-diagram/examples/spec-driven-workflow-approval-gate.png)

**Spec-driven workflow evaluation** (approved, Terraform AI HVP)

![Spec-driven workflow evaluation](skills/hvd-diagram/examples/spec-driven-workflow-evaluation.png)

**Nomad workload identity to Vault** (dry run on a new figure, not reviewed)

![Nomad workload identity to Vault](skills/hvd-diagram/examples/nomad-vault-workload-identity.png)

## Install the skill

### 1. You need

- **Claude Code**: `npm i -g @anthropic-ai/claude-code`, then `/login`.
- **Tools**: APM ≥ 0.39.1, Python 3, PyYAML, and git. On macOS: `brew install apm pyyaml`.
- **Access**: read access to `Pablo-Diaz3/hvd-diagram-skill` on `github.ibm.com`, through `gh auth login --hostname github.ibm.com` or a `GITHUB_TOKEN` with `GITHUB_HOST=github.ibm.com`. `apm auth github.ibm.com --check` confirms APM can read it.
- **Optional**: Node.js and Playwright, for PNG previews: `npm i -g playwright && npx playwright install chromium`. SVG and draw.io output work without them.

You don't need cloud credentials or HashiCorp product licenses. The skill reads and writes local files only.

### 2. Install

For your user account, so every Claude Code session has the skill:

```shell
apm install -g github.ibm.com/Pablo-Diaz3/hvd-diagram-skill#v1.0.0 --target claude
```

Or into one project, where APM records the version in the project's `apm.yml` and `apm.lock.yaml`:

```shell
apm install github.ibm.com/Pablo-Diaz3/hvd-diagram-skill#v1.0.0 --target claude
```

For GitHub Copilot or Cursor, change `--target`, for example `--target copilot`.

### 3. Check it works

```shell
python3 ~/.claude/skills/hvd-diagram/scripts/hvd_diagram.py check \
  ~/.claude/skills/hvd-diagram/examples/agent-governance-architecture.yaml   # 0 layout warning(s)
```

For a project install, use `.claude/` in the project instead of `~/.claude/`. Start `claude` and run `/skills`. The skill is listed as `hvd-diagram`.

To update, run `apm update`. To remove it, run `apm uninstall github.ibm.com/Pablo-Diaz3/hvd-diagram-skill`, with `-g` for a user install. Uninstall removes only the files APM deployed, so build figures in your own working folder, not inside the skill folder.

### Install without APM

```shell
cp -R skills/hvd-diagram ~/.claude/skills/
```

## Repository layout

```text
apm.yml                  APM package manifest
skills/hvd-diagram/      the skill, as installed
  SKILL.md               instructions the agent follows
  README.md              usage, outputs, and the skill's own layout
  reference/             style rules, spec format, Figma and draw.io import
  examples/              YAML spec and rendered PNG for each approved Terraform AI HVP figure, plus a Nomad/Vault dry run
  scripts/               hvd_diagram.py CLI and the hvd/ renderer (SVG, draw.io, lint), bundled icons and font metrics
  assets/                Flight icons license
```

APM treats each `skills/<name>/SKILL.md` as one skill and copies that folder only. Everything the skill needs at run time is inside it.

## Publish a new version

Bump `version:` in `apm.yml`, commit, tag, and push the tag. Consumers pin the tag.

```shell
git tag v1.1.0 && git push origin main --follow-tags
```

## Troubleshooting

**`apm install` fails to authenticate.** For `github.ibm.com`, run `gh auth login --hostname github.ibm.com`, or export `GITHUB_TOKEN` and `GITHUB_HOST=github.ibm.com`. Then run `apm auth github.ibm.com --check`.

**`apm install` exits and asks for a target.** APM found no tool to install into. Pass `--target claude`.

**`No module named yaml`.** Install PyYAML for the `python3` on your `PATH`: `brew install pyyaml`, or `python3 -m pip install pyyaml`.

**No PNG previews.** Node.js or Playwright is missing. The SVG and draw.io files are still written, and the layout lint still runs.

**Import problems in Figma or draw.io.** See [`skills/hvd-diagram/reference/import.md`](skills/hvd-diagram/reference/import.md).
