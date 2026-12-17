---
title: Cheat sheet & getting help
section: Good habits
order: 120
minutes: 3
---

# Cheat sheet

| Task | Command |
|---|---|
| Submit a batch job | `sbatch job.sh` |
| Interactive shell | `srun -t 1:00:00 --pty bash -i` |
| My jobs | `squeue --me` |
| Why pending / when will it start | `squeue --me --start` |
| Cancel | `scancel JOBID` |
| Job details | `scontrol show job JOBID` |
| Finished jobs | `sacct -X -S now-7days` |
| Efficiency | `seff JOBID` |
| Partitions & nodes | `sinfo` |
| Find software | `module spider NAME` |
| Load software | `module load NAME/VERSION` |

## Getting help

- Documentation: [{{ docs_url }}]({{ docs_url }})
- Support: **{{ support_contact }}**
- Include your **job ID**, the **script**, the **error message**, and what you expected to happen.

> [!TIP]
> You can come back to this tutorial any time from Open OnDemand. Your example scripts are kept in `{{ workdir }}`.
