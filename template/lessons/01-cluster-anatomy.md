---
title: How a cluster is laid out
section: Getting started
order: 10
minutes: 5
---

# How a cluster is laid out

<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:1.2em 0">
<div class="callout"><div class="callout-title">Login nodes</div>Where you arrive with SSH. Edit files, compile, submit jobs. <b>Shared by everyone</b> – no heavy work here.</div>
<div class="callout"><div class="callout-title">Slurm</div>The scheduler. You describe what you need; it finds a slot and starts your job when resources are free.</div>
<div class="callout"><div class="callout-title">Compute nodes</div>Where jobs actually run. Many cores, lots of memory, maybe GPUs. You only get here through Slurm.</div>
</div>

Storage (your home directory, project and scratch space) is shared, so the same files are visible on every node.

---

## Partitions: groups of nodes

Nodes are grouped into **partitions** (sometimes called queues). Each has its own limits, such as maximum run time.

```bash run
sinfo --summarize
```

- `A/I/O/T` = Allocated / Idle / Other / Total nodes
- `TIMELIMIT` is the longest a job may run in that partition
- The partition marked `*` is the **default**, used when you don't ask for one

> [!TIP]
> You only need `--partition=name` (`-p name`) when the default isn't right for you.

---

## Looking closer at nodes

```bash run
sinfo --Node --long | head -20
```

Node **states** you'll see:

| State | Meaning |
|---|---|
| `idle` | free, ready for jobs |
| `mix` | some cores in use |
| `alloc` | fully in use |
| `drain` / `down` | out of service – admins are on it |

---

## Where am I right now?

```bash run
hostname; echo "Job $SLURM_JOB_ID has $SLURM_CPUS_ON_NODE CPU(s) on $SLURM_JOB_NODELIST"
```

Every Slurm job gets environment variables like these. Your scripts can use them, for example to start the right number of threads.

```bash run
env | grep ^SLURM_ | sort | head -25
```
