---
title: Batch jobs with sbatch
section: Running jobs
order: 40
minutes: 10
---

# Batch jobs with `sbatch`

Most work on a cluster runs as a **batch job**: a shell script with a few special `#SBATCH` lines at the top that tell Slurm what you need.

You submit it, close your laptop, and the job runs whenever resources are free. Output goes to a file.

```text
 you ──sbatch job.sh──▶ queue (PENDING) ──▶ compute node (RUNNING) ──▶ COMPLETED
                                                    │
                                                    └──▶ slurm-<jobid>.out
```

---

## Anatomy of a job script

```bash file=hello.sbatch
#!/bin/bash
#SBATCH --job-name=hello          # name shown in squeue
#SBATCH --time=00:05:00           # wall time limit  (HH:MM:SS)
#SBATCH --ntasks=1                # number of processes
#SBATCH --cpus-per-task=1         # cores per process
#SBATCH --mem=1G                  # memory for the whole job
#SBATCH --output=hello_%j.out     # %j becomes the job ID

echo "Hello from $(hostname)"
echo "Job $SLURM_JOB_ID started at $(date)"
sleep 30
echo "Done at $(date)"
```

Press **Save** to put this in `{{ workdir }}`.

> [!NOTE]
> `#SBATCH` lines must come **before** the first real command. After that, Slurm treats them as ordinary comments.

---

## Submit it

```bash run
cd {{ workdir }} && sbatch hello.sbatch
```

Slurm answers with a job ID. Watch it:

```bash run
squeue --me
```

After about 30 seconds it disappears from the queue. Read the output:

```bash run
cd {{ workdir }} && ls -lt hello_*.out | head -3 && cat "$(ls -t hello_*.out | head -1)"
```

---

## Check before you queue: `--test-only`

Not sure your request makes sense? Ask Slurm when it *would* start, without actually submitting:

```bash run
cd {{ workdir }} && sbatch --test-only hello.sbatch
```

## One-liners: `--wrap`

For a quick single command you can skip the script file:

```bash run
cd {{ workdir }} && sbatch --time=2 --mem=500M --job-name=wrapdemo --output=wrap_%j.out --wrap="hostname; date"
```

---

## The options you'll use most

| Option | Short | Example | Meaning |
|---|---|---|---|
| `--time` | `-t` | `-t 2:00:00` | wall time; also `1-12:00:00` for 1 day 12 h |
| `--ntasks` | `-n` | `-n 4` | processes (MPI ranks) |
| `--cpus-per-task` | `-c` | `-c 8` | threads per process |
| `--mem` | | `--mem=16G` | memory per node |
| `--mem-per-cpu` | | `--mem-per-cpu=2G` | memory per core (use one or the other) |
| `--nodes` | `-N` | `-N 2` | nodes |
| `--partition` | `-p` | `-p {{ partition }}` | which partition |
| `--output` / `--error` | `-o` / `-e` | `-o run_%j.log` | where stdout/stderr go |
| `--mail-type` | | `--mail-type=END,FAIL` | email when it ends or fails |

Command-line options **override** the `#SBATCH` lines: `sbatch -t 1:00:00 hello.sbatch`

> [!TIP]
> Ask for a bit more time than you need, not 10× more. Shorter jobs start sooner because the scheduler can fit them into gaps (*backfill*). The longest you can ask for here is about `{{ max_walltime }}`.

---

## Threads: tell your program what you got

If your program uses threads (OpenMP, NumPy/BLAS, R parallel...), match it to `--cpus-per-task`:

```bash file=threads.sbatch
#!/bin/bash
#SBATCH --job-name=threads
#SBATCH --time=00:05:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=2G
#SBATCH --output=threads_%j.out

export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK
echo "Running with $OMP_NUM_THREADS threads on $(hostname)"
nproc
```

```bash run
cd {{ workdir }} && sbatch threads.sbatch
```

> [!WARNING]
> Starting more threads than cores you asked for doesn't make things faster – the threads fight over the same cores.
