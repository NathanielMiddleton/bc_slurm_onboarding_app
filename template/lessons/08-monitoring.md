---
title: Watching & managing your jobs
section: Monitoring
order: 80
minutes: 7
---

# Watching your jobs

```bash run
squeue --me
```

A more readable layout, including the **reason** a job is waiting:

```bash run
squeue --me -o "%.10i %.20j %.8T %.10M %.10l %.5C %.8m %R"
```

| State | Meaning |
|---|---|
| `PD` pending | waiting in the queue |
| `R` running | |
| `CG` completing | finishing up |
| `CD` completed / `F` failed / `TO` timeout / `OOM` out of memory | (see `sacct`) |

---

## Why is my job pending?

The last column of `squeue` gives the **reason**:

| Reason | Meaning | What to do |
|---|---|---|
| `Priority` | others are ahead of you | wait – it's normal |
| `Resources` | you're next; waiting for nodes to free up | wait |
| `QOSMaxCpuPerUserLimit`, `AssocGrp...` | you hit a usage limit | wait for your other jobs, or ask for less |
| `ReqNodeNotAvail` | requested nodes are down or reserved (maintenance?) | check announcements |
| `PartitionTimeLimit` | asked for more time than the partition allows | lower `--time` – it will **never** start otherwise |
| `BadConstraints` | no node has that feature combination | fix `--constraint` |

```bash run
squeue --me --start
```

---

## Details, changes, cancelling

```bash run
scontrol show job $SLURM_JOB_ID | head -30
```

```bash
scancel 12345                   # cancel one job
scancel -u $USER                 # cancel ALL your jobs (careful!)
scancel -u $USER --state=PENDING # only the ones still waiting
scancel -u $USER --name=hello    # by job name
scontrol hold 12345             # keep a pending job from starting
scontrol release 12345
scontrol update JobId=12345 TimeLimit=1:00:00   # you can only lower limits
```

---

## History with `sacct`

`squeue` only shows current jobs. `sacct` shows finished ones:

```bash run
sacct -X --starttime=now-1days --format=JobID,JobName%20,Partition,State,ExitCode,Elapsed
```

- `-X` shows one line per job (hides the steps)
- `ExitCode` `0:0` = success. The first number is your program's exit code, the second is the signal that killed it.
