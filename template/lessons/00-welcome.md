---
title: Welcome & how to use this app
section: Getting started
order: 0
minutes: 2
summary: What this tutorial covers and how the buttons work
---

# Welcome to {{ site_name }}

<p class="lead">A hands-on introduction to running work on the cluster with <b>Slurm</b>.</p>

By the end you will be able to:

- log in with SSH keys instead of passwords
- find and load software with **modules**
- submit **batch**, **interactive** and **array** jobs
- ask for the right hardware (**features**, **GPUs**)
- check how efficiently your jobs used what they asked for

---

## You are already running a Slurm job

This tutorial itself runs *inside* a Slurm job, on a compute node:

| | |
|---|---|
| Your user | `{{ user }}` |
| Compute node | `{{ short_host }}` |
| Job ID | `{{ job_id }}` |

Everything you try in the practice terminal runs **for real**, as you, on that node.

---

## How this app works

- Use [[←]] [[→]] (or the buttons) to move between slides, [[F]] to present full screen.
- Code blocks have buttons:
  - **Copy** – copy it to paste into your own terminal
  - **▶ Run** – run it here and see the output in the practice terminal
  - **⤓ Save** – save an example script into `{{ workdir }}`
- [[T]] opens the **practice terminal**. Type any command, one at a time.
- **Open full terminal** gives you a real shell on this node, for interactive programs like editors.

```bash run
echo "Hello $USER, this is $(hostname) and the time is $(date +%H:%M)"
```

> [!TIP]
> Your progress is remembered in this browser. Lessons you have finished get a green tick.
