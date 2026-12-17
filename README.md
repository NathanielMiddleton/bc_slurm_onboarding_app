# Slurm Onboarding — an Open OnDemand interactive app

A slide-style, hands-on tutorial for new cluster users. It launches as a small
Slurm job, serves lessons from that compute node, and includes a **practice
terminal** so every example can be run for real.

- **Any cluster:** `cluster: "*"` in `form.yml`, with partitions offered as a drop-down via `auto_queues` (Open OnDemand 3.1+)
- **No account specification:** the job uses each user's default Slurm account
- **No dependencies:** only `python3` (3.6+, standard library) on compute nodes
- **Admin on/off switches** for every lesson and feature, in one INI file
- **Lessons are plain Markdown:** add a `.md` file and it appears

Lessons shipped: welcome · cluster layout · SSH keys (with a key installer
and permission checker) · modules · `sbatch` · `srun`/`salloc` · job arrays ·
features & GPUs · monitoring & pending reasons · utilization (`seff`, `sacct`,
`sstat`) · good-citizen habits · handy tricks (dependencies, signals, output
patterns) · cheat sheet.

## Install

```bash
sudo cp -r slurm_onboarding /var/www/ood/apps/sys/
# or, to try it as a sandbox app first:
cp -r slurm_onboarding ~/ondemand/dev/
```

It appears under **Interactive Apps → Training**. Nothing to restart.

Then set your site details (site name, login host, support contact, docs URL)
in `template/lessons/lessons.conf` under `[variables]` — or, better, in the
upgrade-safe override file below.

### Requirements

| Need | Notes |
|---|---|
| Open OnDemand 3.1+ | for `cluster: "*"` and the `auto_queues` partition drop-down |
| `python3` ≥ 3.6 on compute nodes | if it's only available as a module, add `module load python` in `template/script.sh.erb` |
| Reverse proxy to compute nodes | the standard OOD `host_regex` setup used by Jupyter/RStudio apps |
| (optional) OOD Shell app reaching compute nodes | for the "Open full terminal" button; nodes must match `OOD_SSHHOST_ALLOWLIST` |

## Turning things on and off

Edit `template/lessons/lessons.conf`:

```ini
[lessons]
07-features-gpus = off        ; hide a lesson

[features]
terminal    = off             ; no free typing...
run_buttons = on              ; ...but slide "Run" buttons still work
key_install = off             ; you manage keys via an identity portal
```

Changes apply on the user's next browser refresh — no restart, no new session.

### Upgrade-safe site customisation

Keep your changes outside the app directory so upgrading the app never
overwrites them:

```
/etc/ood/config/apps/slurm_onboarding/
├── lessons.conf          # only the keys you want to change
└── lessons/
    ├── 04-sbatch.md      # replaces the shipped lesson with the same name
    ├── 20-our-storage.md # adds a new lesson
    └── assets/           # images for your lessons
```

`template/script.sh.erb` picks these up automatically. Set `ONBOARD_SITE_DIR`
to use a different path.

## Adding a lesson

See `template/lessons/README.md`. In short: copy `99-lesson-template.md`,
rename it, set `enabled: true`, write Markdown. A line with only `---` starts
a new slide. Fenced blocks get buttons:

````markdown
```bash run
squeue --me
```

```bash file=myjob.sbatch
#!/bin/bash
#SBATCH --time=5
hostname
```
````

## How it works

```
Browser ──▶ OOD (/rnode/<node>/<port>/) ──▶ onboard.py in the user's job
                                              ├── renders lessons/*.md as slides
                                              ├── runs practice commands as the user
                                              └── SSH key check / install helper
```

| File | Purpose |
|---|---|
| `manifest.yml`, `icon.png` | app name, category, icon |
| `form.yml` | session form: partition (`auto_queues` drop-down), hours, cores, memory. **No account.** |
| `submit.yml.erb` | Slurm request; sets no account/`accounting_id` |
| `view.html.erb` | Connect button + link to the OOD shell on the node |
| `template/before.sh.erb` | picks a port, generates the session token |
| `template/script.sh.erb` | starts the server (choose Python here) |
| `template/server/onboard.py` | web server (stdlib only) |
| `template/server/mdslides.py` | the small Markdown → slide renderer |
| `template/lessons/` | lessons + `lessons.conf` |

### Security notes

- The server runs **as the user**, inside their own job, so the practice
  terminal can do exactly what the user could do in an SSH session — no more.
- Every request needs the per-session token (set as an HttpOnly cookie on
  Connect); write requests also need the token in a header, which blocks
  cross-site requests. Other OOD users can't use someone else's session.
- "Run" buttons only execute the exact command written in an enabled lesson;
  the browser sends a block ID, not the command text. Same for "Save".
- The key installer only accepts a validated single-line OpenSSH **public**
  key, refuses anything that looks like a private key, backs up
  `authorized_keys` first, and fixes permissions.
- Interactive programs (`vim`, `less`, `srun --pty`, `salloc`...) are refused
  in the practice terminal because it has no TTY; each command has a timeout
  (default 120 s, `--timeout` in `script.sh.erb`).

### Testing without OOD

```bash
cd template
ONBOARD_TOKEN=test python3 server/onboard.py --port 8080 \
  --lessons lessons --conf lessons/lessons.conf
# open http://localhost:8080/login?token=test
```
