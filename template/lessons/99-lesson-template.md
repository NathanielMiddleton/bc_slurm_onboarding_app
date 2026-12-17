---
title: Lesson template (copy me)
section: Authoring
order: 990
minutes: 1
enabled: false
summary: Shows every formatting feature; disabled by default
---

# Writing a lesson

Copy this file, rename it (e.g. `13-my-topic.md`), and edit. The file name
without `.md` is the **lesson id** used in `lessons.conf`.

- Front matter at the top: `title`, `section`, `order`, `minutes`, `enabled`
- A line with only `---` starts a **new slide**
- Variables from `lessons.conf`: {{ site_name }}, {{ support_contact }}, {{ user }}

---

## Text and lists

Normal **bold**, *italic*, `inline code`, [a link](https://slurm.schedmd.com), and keys like [[Ctrl]]+[[C]].

1. Numbered
2. Lists
   - with nested
   - bullets

| Tables | work |
|---|---|
| like | this |

---

## Callouts

> [!NOTE]
> Notes.

> [!TIP]
> Tips.

> [!WARNING]
> Warnings.

> [!TRY]
> An exercise for the learner.

---

## Code blocks

```bash
echo "Copy button only"
```

```bash run
echo "Copy + Run button - runs in the practice terminal"
```

```bash file=example.sh
#!/bin/bash
echo "Copy + Save button - saved to {{ workdir }}/example.sh"
```

Images go in `lessons/assets/`: `![diagram](assets/my-diagram.png)`

Widgets: `<div data-widget="ssh-keys"></div>`
