---
title: Being a good cluster citizen
section: Good habits
order: 100
minutes: 6
---

# Being a good cluster citizen

The cluster is shared by many people. A few habits keep it fast and fair for everyone – including you.

1. **No heavy work on login nodes.** Editing, compiling small things, submitting jobs: fine. Long runs, big data processing, many-core programs: use a job.
2. **Right-size requests.** Check `seff` and adjust. Smaller, accurate requests start sooner.
3. **Use arrays, not loops of `sbatch`.** One array of 1 000 tasks beats 1 000 jobs.
4. **Clean up interactive sessions.** Exit `srun --pty` and stop OOD sessions when done.
5. **Test small first.** Run one input for 5 minutes before launching 500 tasks for 2 days.

---

## Storage: the right place for each file

| Where | Typical use | Notes |
|---|---|---|
| Home `~` | scripts, configs, small code | small quota, backed up |
| Project / group space | shared data and results | larger, often backed up |
| Scratch `{{ scratch_dir }}` | big temporary files while jobs run | fast, **not backed up**, may be purged |
| Node-local `$TMPDIR` | very I/O-heavy temporary files | deleted when the job ends |

```bash run
echo "home: $HOME"; df -h $HOME 2>/dev/null | tail -1; echo "TMPDIR in this job: ${TMPDIR:-unset}"
```

> [!WARNING]
> Scratch is not backed up. Copy results you want to keep to project storage.

---

## Lots of small files hurt

Shared filesystems handle a few big files well and millions of tiny files badly.

- Bundle outputs: `tar czf results.tar.gz results/`
- Write one file per task, not one file per tiny record
- Avoid `ls` or `find` over huge directories in a loop

## Don't hard-code resources

```bash
# good: follows whatever you asked Slurm for
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK
python train.py --workers $SLURM_CPUS_PER_TASK
```
