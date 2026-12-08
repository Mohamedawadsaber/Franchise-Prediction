# ☁️ Cloud CPU Core Allocator

A Python desktop tool that models how limited CPU cores can be shared among competing cloud workloads, using the **Fractional Knapsack** greedy algorithm.

## The Problem

A cluster has `W` cores, and the services request more than that. Each service `i` has:

- `c_i`: requested cores
- `v_i`: priority value gained if its request is fully served

Allocating by priority alone or by arrival order can leave value on the table. The goal is to maximize the total value gained without exceeding `W`.

```
maximize    Σ v_i · x_i
subject to  Σ c_i · x_i ≤ W
            0 ≤ x_i ≤ 1
```

`x_i` is the share of service `i`'s request that is granted.

## The Algorithm

1. Compute each service's **value density**: `v_i / c_i`
2. Sort services by density, highest first
3. Grant full requests while capacity allows
4. Give the boundary service the remaining cores (a fractional share)
5. Queue the rest

**Complexity:** `O(n log n)` time, dominated by sorting.

### Why Greedy Is Optimal Here

By an exchange argument: if an allocation gives cores to a lower-density service while a higher-density one is not fully served, moving cores to the higher-density service never lowers the total value. Repeating this exchange leads to the greedy allocation.

This relies on allocations being divisible and value growing in proportion to the share granted.

## Example

Capacity `W = 64` cores (illustrative values):

| Service | Cores `c_i` | Value `v_i` | Density | Allocated | Value gained | Status |
|---|---:|---:|---:|---:|---:|---|
| A | 32 | 96 | 3.0 | 32 | 96 | Full Share |
| B | 24 | 60 | 2.5 | 24 | 60 | Full Share |
| C | 16 | 32 | 2.0 | 8 | 16 | Fractional |
| D | 8 | 8 | 1.0 | 0 | 0 | Queued |

**Total value gained: 172**, using all 64 cores.

## Features

- Adjustable cluster capacity (`W`), with 64-core and 128-core benchmark scenarios
- Service management: add, select, delete or clear workloads
- Embedded Matplotlib and Seaborn dashboard:
  - Requested vs. allocated cores
  - Value density ranking
  - Cluster utilization
- Scrollable allocation table with share percentage, value gained and status (`Full Share`, `Fractional`, `Queued`)

## Getting Started

You need Python 3 with Tkinter.

```bash
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>
pip install matplotlib seaborn
python <main-file>.py
```

On some Linux distributions, Tkinter is installed separately (for example, `sudo apt install python3-tk`).

## Tech Stack

Python · Tkinter · Matplotlib · Seaborn

## Limitations

- Only one resource (CPU cores) is modeled
- No guaranteed minimum per service
- No preemption or migration costs
- No scheduling over time
- Assumes a service can benefit from a partial allocation

## Possible Extensions

- [ ] Minimum core guarantees
- [ ] Preemption costs
- [ ] Multi-resource constraints (CPU, memory, GPU)
- [ ] Integer-core or all-or-nothing allocation (needs a different algorithm, as the greedy method is no longer guaranteed optimal)

Feedback and suggestions are welcome.
