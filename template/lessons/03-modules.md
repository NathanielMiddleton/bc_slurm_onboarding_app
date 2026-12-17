---
title: Finding software with modules
section: Software
order: 30
minutes: 8
---

# Finding software with modules

Clusters offer many versions of the same software. **Environment modules** let you pick which ones you want, without them interfering with each other.

```bash run
module --version 2>&1 | head -3
```

| Command | What it does |
|---|---|
| `module avail` | list modules you can load right now |
| `module spider NAME` | search *everything*, including hidden versions (Lmod) |
| `module load NAME/VERSION` | add software to your environment |
| `module list` | show what's loaded |
| `module unload NAME` | remove one |
| `module purge` | remove everything – clean start |

---

## Search, then load

```bash run
module avail 2>&1 | head -40
```

Search for something specific (replace `python`):

```bash run
module spider python 2>&1 | head -30
```

> [!TIP]
> `module spider name/version` tells you if some *other* module (for example a compiler) has to be loaded first.

---

## Load and check

```bash run
module purge; module load python 2>&1; module list 2>&1; which python3; python3 --version
```

> [!IMPORTANT]
> **Always pin versions in job scripts**: `module load python/3.11.5`, not `module load python`. Defaults change when admins install new versions, and your results should be reproducible.

---

## Modules in a job script

Jobs start with a fresh environment, so load modules **inside** the script:

```bash
#!/bin/bash
#SBATCH --time=00:10:00

module purge                 # start clean, don't inherit surprises
module load python/3.11.5    # exactly what you tested with

python3 analysis.py
```

**Save a set you use often** (Lmod):

```bash
module load gcc/12.2.0 openmpi/4.1.5
module save mytools          # later: module restore mytools
```
