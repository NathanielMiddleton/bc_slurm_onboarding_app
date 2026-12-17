---
title: Did my job use what it asked for?
section: Monitoring
order: 90
minutes: 10
---

# Did my job use what it asked for?

Asking for too much **wastes** resources and makes your jobs wait longer. Asking for too little gets them **killed**. Checking usage after each new kind of job is how you right-size.

| Tool | When | Shows |
|---|---|---|
| `seff JOBID` | after the job | CPU & memory efficiency in plain English |
| `sacct -j JOBID` | after the job | detailed accounting per step |
| `sstat -j JOBID` | **while** running | live usage of running steps |
| `top`, `nvidia-smi` on the node | while running | live per-process view |

---

## `seff`: the quick report card

Pick one of your recent jobs (for example the `hello` job) and check it:

```bash run
JOB=$(sacct -X -n -S now-2days -s CD,F,TO,OOM -o JobID | tail -1 | tr -d ' '); echo "Job $JOB"; seff $JOB 2>/dev/null || echo "seff is not installed here - use sacct (next slide)"
```

How to read it:

- **CPU Efficiency** = CPU time used ÷ (cores × elapsed time). For `-c 8`, 12% means your program really used about 1 core.
- **Memory Efficiency** = peak memory ÷ requested. 5% of 64 GB? Ask for 8 GB next time.

---

## `sacct`: the details

```bash run
sacct -S now-2days --format=JobID%15,JobName%15,Elapsed,Timelimit,NCPUS,TotalCPU,ReqMem,MaxRSS,State | head -30
```

| Field | Meaning |
|---|---|
| `Elapsed` vs `Timelimit` | how long it ran vs. how long you asked for |
| `TotalCPU` | CPU time actually used (all cores added up) |
| `NCPUS` | cores allocated |
| `ReqMem` / `MaxRSS` | memory requested / peak used (on the `.batch` or step line) |
| `State` | `OUT_OF_MEMORY` or `TIMEOUT` = ask for more next time |

> [!TIP]
> Rule of thumb: request about **20–30% more** than the peak you measured, for both memory and time.

---

## Live: `sstat` and the node itself

For a running job, `sstat` shows the current usage of its steps:

```bash run
sstat -a -j $SLURM_JOB_ID --format=JobID,AveCPU,MaxRSS,NTasks 2>&1 | head
```

Or look directly at the node it's running on (find it with `squeue --me`):

```bash
srun --jobid=12345 --overlap --pty top -u $USER        # CPU / memory
srun --jobid=12345 --overlap --pty nvidia-smi           # GPUs
```

---

## Try it: a deliberately wasteful job

This job asks for 4 cores and 4 GB but uses 1 core and almost no memory.

```bash file=wasteful.sbatch
#!/bin/bash
#SBATCH --job-name=wasteful
#SBATCH --time=00:05:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=4G
#SBATCH --output=wasteful_%j.out

# a single-threaded busy loop for ~40 seconds
end=$((SECONDS+40)); while [ $SECONDS -lt $end ]; do :; done
echo done
```

```bash run
cd {{ workdir }} && sbatch wasteful.sbatch
```

When it finishes (about a minute), check it. You should see roughly **25% CPU efficiency** and very low memory efficiency:

```bash run
JOB=$(sacct -X -n -S now-1days --name=wasteful -o JobID | tail -1 | tr -d ' '); seff $JOB 2>/dev/null || sacct -j $JOB --format=JobID,Elapsed,NCPUS,TotalCPU,ReqMem,MaxRSS,State
```
