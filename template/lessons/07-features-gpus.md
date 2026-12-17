---
title: Asking for specific hardware
section: Running jobs
order: 70
minutes: 7
---

# Asking for specific hardware

Not every node is the same. Admins tag nodes with **features** (CPU type, network, memory size...) and describe special hardware as **GRES** (generic resources – usually GPUs).

```bash run
sinfo -o "%20N %10c %10m %30f %20G" | head -25
```

Columns: nodes, cores, memory (MB), **features**, **GRES**.

---

## Features: `--constraint`

```bash
#SBATCH --constraint={{ example_feature }}              # must have this feature
#SBATCH --constraint="{{ example_feature }}&ib"         # both (AND)
#SBATCH --constraint="skylake|icelake"   # either (OR)
#SBATCH --constraint="[skylake|icelake]" # either, but all nodes the same kind
```

Try it without queueing a job:

```bash run
sbatch --test-only --time=5 --constraint={{ example_feature }} --wrap=hostname
```

> [!TIP]
> Only add constraints you really need. Every constraint shrinks the set of nodes your job can use, so it may wait longer.

---

## GPUs: `--gres` / `--gpus`

```bash
#SBATCH --gres={{ example_gpu }}          # 1 GPU of any type
#SBATCH --gres=gpu:a100:2    # 2 GPUs of type a100 (if your site names types)
#SBATCH --gpus=2             # newer syntax, same idea
```

Many sites put GPU nodes in their own partition – add `-p` with its name if so.

Inside the job, check what you got:

```bash
echo $CUDA_VISIBLE_DEVICES
nvidia-smi
```

> [!WARNING]
> A GPU job should actually use the GPU. Check with `nvidia-smi` while it runs (see the *utilization* lesson). An idle GPU is the most expensive idle resource on the cluster.

---

## Memory and exclusive nodes

```bash
#SBATCH --mem=0            # all the memory on the node
#SBATCH --exclusive        # don't share the node with other jobs
```

Use these only when you need them – they can make your job wait much longer.
