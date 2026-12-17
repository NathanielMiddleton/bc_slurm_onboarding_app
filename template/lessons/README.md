# Writing lessons

Each `.md` file in this folder is one lesson. The file name without `.md` is
the **lesson id** (used in `lessons.conf`). Files starting with `_` or `.`,
and this README, are ignored.

Edit a lesson, refresh the browser, see the change. No restart needed.

## Front matter

```yaml
---
title: Checking disk quotas      # shown in the sidebar
section: Good habits             # sidebar group heading
order: 105                       # sort order (shipped lessons use 0, 10, 20...)
minutes: 5                       # optional, shown under the title
enabled: true                    # default; lessons.conf overrides this
---
```

## Slides

A line containing only `---` starts a new slide. Keep slides short: one idea,
one example. If it scrolls, split it.

## Formatting

| You write | You get |
|---|---|
| `# Title`, `## Heading`, `### Sub` | headings |
| `**bold**`, `*italic*`, `` `code` `` | inline styles |
| `[text](https://...)` | link (external links open a new tab) |
| `![alt](assets/pic.png)` | image from `lessons/assets/` |
| `[[Ctrl]]` | a keyboard key |
| `- item` / `1. item` (indent 2+ spaces to nest) | lists |
| `| a | b |` + `|---|---|` | table |
| `> [!TIP]` / `NOTE` / `WARNING` / `IMPORTANT` / `CAUTION` / `TRY` | callout box |
| a block starting with `<` | raw HTML, passed through |

## Code blocks with buttons

| Info string | Buttons |
|---|---|
| ` ```bash ` | Copy |
| ` ```bash run ` | Copy + **Run** in the practice terminal |
| ` ```bash file=name.sbatch ` | Copy + **Save** to the user's work dir (`~/slurm-onboarding`) |

Tips for `run` blocks:

- They run on the compute node **inside the tutorial's own job**, without a
  TTY, with a timeout. Keep them quick and non-interactive.
- Start with `cd {{ workdir }} &&` when they use saved files.
- Prefer safe demos: `sbatch --test-only`, short `--time`, small `--mem`.
- `srun` here starts a *step* of the tutorial job, not a new job.
- Never put `--account` in examples; jobs use the default account.

## Variables

`{{ name }}` is replaced everywhere, including inside code blocks.

- From `lessons.conf` `[variables]`: `site_name`, `login_host`,
  `support_contact`, `docs_url`, `scratch_dir`, ... (add your own)
- Automatic: `user`, `host`, `short_host`, `cluster`, `job_id`, `partition`,
  `workdir`

## Widgets

```html
<div data-widget="ssh-keys"></div>
```

Shows the user's SSH permission checks, installed key fingerprints, and (if
`key_install = on`) a box to add a public key. New widgets are added in
`server/static/app.js` (`WIDGETS`).

## Site lessons that survive upgrades

Put them in `/etc/ood/config/apps/slurm_onboarding/lessons/`. A file there
with the same name as a shipped lesson replaces it.
