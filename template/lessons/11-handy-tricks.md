---
title: Handy tricks
section: Good habits
order: 110
minutes: 8
---

# Handy tricks

## Chain jobs with dependencies

Start job B only after job A succeeds:

```bash
A=$(sbatch --parsable prepare.sbatch)
B=$(sbatch --parsable --dependency=afterok:$A analyse.sbatch)
sbatch --dependency=afterany:$B cleanup.sbatch
```

| Type | Starts when the earlier job... |
|---|---|
| `afterok` | finished successfully |
| `afternotok` | failed |
| `afterany` | finished, either way |
| `singleton` | no other job with the same name of yours is running |

```bash run
cd {{ workdir }} && A=$(sbatch --parsable --time=2 --wrap="sleep 20") && B=$(sbatch --parsable --time=2 --dependency=afterok:$A --wrap="echo B ran after $A") && echo "A=$A B=$B" && squeue --me -o "%.10i %.8T %.20R"
```

---

## Get emailed

```bash
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=you@example.edu
```

## Name output files clearly

| Pattern | Becomes |
|---|---|
| `%j` | job ID |
| `%x` | job name |
| `%A` / `%a` | array job ID / task ID |
| `%u` | your user name |
| `%N` | first node name |

```bash
#SBATCH --output=logs/%x_%j.out     # make sure logs/ exists first!
```

---

## Defaults you set once

Environment variables that start with `SBATCH_` act like options:

```bash
export SBATCH_TIMELIMIT=01:00:00   # in ~/.bashrc
```

## Exit codes and signals

- Make scripts stop at the first error: `set -euo pipefail` under the `#SBATCH` lines.
- Before a timeout, Slurm can warn you so you can save progress:

```bash
#SBATCH --signal=B:USR1@300        # signal the script 5 min before the limit
trap 'echo "saving checkpoint"; cp state.tmp state.chk' USR1
./long_program & wait
```

---

## See what Slurm would give you

```bash run
scontrol show partition 2>/dev/null | grep -E "PartitionName|MaxTime|DefMemPerCPU|MaxNodes" | head -20
```

```bash run
sacctmgr -n show qos format=Name%15,MaxWall,MaxTRESPU%30 2>/dev/null | head
```
