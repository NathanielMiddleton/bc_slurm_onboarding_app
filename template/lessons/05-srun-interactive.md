---
title: Interactive work with srun & salloc
section: Running jobs
order: 50
minutes: 8
---

# Interactive work: `srun` and `salloc`

Sometimes you want to **type commands on a compute node** – to test, debug, or compile something big.

| Command | Use it to |
|---|---|
| `srun --pty bash` | get a shell on a compute node (from a login node) |
| `salloc` | reserve resources, then run several `srun` steps in them |
| `srun cmd` inside a job | launch `cmd` as a *job step* – how MPI programs are started |

---

## An interactive shell

From a **login node**:

```bash
srun --time=1:00:00 --cpus-per-task=2 --mem=4G --pty bash -i
```

Your prompt changes to a compute node name. Work as normal, then `exit` to give the resources back.

> [!WARNING]
> The clock is ticking while you're idle. **Exit** when you're done – an abandoned interactive job blocks resources others are waiting for.

> [!NOTE]
> The practice terminal here has no TTY, so `--pty` won't work in it. Try this in **Open full terminal** or your own SSH session.

---

## `salloc`: reserve first, run steps after

```bash
salloc --time=30:00 --ntasks=4 --mem-per-cpu=1G
# ... wait for "Granted job allocation 12345" ...
srun hostname          # runs 4 copies, one per task
srun -n 1 ./my_test    # runs 1 copy
exit                   # release the allocation
```

---

## `srun` inside a job = job steps

You're inside job `{{ job_id }}` right now, so `srun` here starts a **step** of this job instead of a new job:

```bash run
srun --ntasks=1 hostname
```

Each step is tracked separately, which is useful for timing:

```bash run
sacct -j $SLURM_JOB_ID --format=JobID,JobName%20,Elapsed,State
```

In batch scripts, use `srun` to launch parallel programs:

```bash
#SBATCH --ntasks=8
module load openmpi/4.1.5
srun ./my_mpi_program          # 8 ranks, placed by Slurm
```

> [!TIP]
> Prefer `srun` over `mpirun` in Slurm jobs: Slurm then knows about every process and can clean them all up and account for them.
