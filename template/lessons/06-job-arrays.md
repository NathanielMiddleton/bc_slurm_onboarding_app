---
title: Many similar jobs with arrays
section: Running jobs
order: 60
minutes: 10
---

# Many similar jobs: job arrays

Need to run the same script on 100 input files? **Don't** submit 100 jobs in a loop. Submit **one array job** with 100 *tasks*.

- One `sbatch`, one job ID, easy to monitor and cancel
- Each task gets its own number in `$SLURM_ARRAY_TASK_ID`
- Far easier on the scheduler than thousands of separate jobs

```bash
#SBATCH --array=1-100        # tasks 1..100
#SBATCH --array=0-9:2        # 0,2,4,6,8
#SBATCH --array=1,5,42       # exactly these
#SBATCH --array=1-500%20     # 500 tasks, at most 20 running at once
```

---

## A first array

```bash file=array.sbatch
#!/bin/bash
#SBATCH --job-name=array-demo
#SBATCH --time=00:05:00
#SBATCH --mem=500M
#SBATCH --array=1-5
#SBATCH --output=array_%A_%a.out   # %A = array job ID, %a = task ID

echo "I am task $SLURM_ARRAY_TASK_ID of job $SLURM_ARRAY_JOB_ID on $(hostname)"
sleep $(( SLURM_ARRAY_TASK_ID * 3 ))
```

```bash run
cd {{ workdir }} && sbatch array.sbatch && sleep 2 && squeue --me
```

```bash run
cd {{ workdir }} && tail -n +1 array_*.out 2>/dev/null | tail -20
```

---

## Mapping task IDs to inputs

The common pattern: a text file with **one input per line**, and each task picks *its* line.

```bash file=make_inputs.sh
#!/bin/bash
# creates 5 small input files and a list of them
mkdir -p inputs
for i in 1 2 3 4 5; do seq $((i*10)) > inputs/sample_$i.txt; done
ls inputs/*.txt > inputs.txt
cat inputs.txt
```

```bash run
cd {{ workdir }} && bash make_inputs.sh
```

```bash file=array_files.sbatch
#!/bin/bash
#SBATCH --job-name=count-lines
#SBATCH --time=00:05:00
#SBATCH --mem=500M
#SBATCH --array=1-5
#SBATCH --output=count_%A_%a.out

INPUT=$(sed -n "${SLURM_ARRAY_TASK_ID}p" inputs.txt)
echo "Task $SLURM_ARRAY_TASK_ID processing $INPUT"
wc -l "$INPUT"
```

```bash run
cd {{ workdir }} && sbatch array_files.sbatch
```

---

## Managing arrays

```bash
squeue --me                    # pending tasks shown compactly: 12345_[3-100]
scancel 12345                  # cancel the whole array
scancel 12345_7                # cancel only task 7
scancel 12345_[50-100]         # cancel a range
scontrol update JobId=12345 ArrayTaskThrottle=5   # change the %limit
sbatch --array=7,19 job.sh     # re-run only the tasks that failed
```

> [!TIP]
> Each task is like a separate job – the `#SBATCH` resources (time, memory, cores) are **per task**.
