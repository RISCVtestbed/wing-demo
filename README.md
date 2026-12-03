# Wing Demo

Design a wing, test it in a simulated wind tunnel, then find out whether a plane with that wing can take off and how far it can fly.

The airflow is calculated by a parallel Fortran solver that uses every core available to it (up to 8 by default), so the demo also shows what parallel computing can do.

## Install

You need Ubuntu (24.04 or later) on any machine, including RISC-V. Download this repository, open a terminal in its folder, and run:

```bash
./install.sh
```

## Run

Open **Wing Demo** from your applications menu, or run:

```bash
./wing-demo
```

To trade accuracy against speed, add `--accuracy`. It scales the solver's grid and number of iterations, and the default is 1:

```bash
./wing-demo --accuracy 2     # finer, takes about 16 times as long
./wing-demo --accuracy 0.5   # coarser, takes about a sixteenth of the time
```

## Running the solver on another machine

The solver can run on another machine, such as a cluster, while the demo stays on this one. Copy `remote.example.ini` to `~/.config/wing-demo/remote.ini`, fill it in, build the solver on the other machine, and run:

```bash
./wing-demo --remote                   # uses ~/.config/wing-demo/remote.ini
./wing-demo --remote cluster.ini       # or give the settings file
```

On the other machine, build the solver with `make -C solver mpi`. This builds `windtunnel-mpi`, which splits the grid into strips of rows, one for each MPI process, and uses OpenMP threads within each process. It gives the same results as `windtunnel`.

Set `launcher` to `mpiexec` to start the solver straight away (add options such as `--hostfile ~/machines` with `mpiexec_options`), or to `slurm` to submit it as a job with `sbatch` and wait for it to finish. Each run uses ssh only (no scp): the results come back over the ssh connection, and the run's folder on the other machine is removed afterwards. ssh must be able to log in without a password, for example with a key.

## Using the demo

1. Use the sliders to design your wing.
2. Press **2. Simulate** to see how air flows around it, then switch between **Flow** and **Pressure**.
3. Press **3. Take off** to see if the plane leaves the runway, with the cockpit dashboard underneath.
4. The range map then opens by itself to show how far it can fly on a tank of fuel. Press **4. Range** to see it again.
5. Press **New Simulation** to try to do better.

Each simulation is recorded in a daily log in `~/.local/share/wing-demo/`.

## For developers

| Path | Contents |
| --- | --- |
| `solver/` | Fortran flow solver. Reads `config.txt` and writes binary results to the current folder. `make` builds `windtunnel`, which uses OpenMP; `make mpi` builds `windtunnel-mpi`, which also uses MPI. |
| `wing-demo` | Launcher. Always uses the system Python, so an active venv or conda environment can't get in the way. |
| `app/main.py` | Main window. |
| `app/simulation.py` | Wing shapes, running the solver, reading its results. |
| `app/flight.py` | Take-off and range physics. |
| `app/takeoff_window.py` | Runway animation and dashboard. |
| `app/range_window.py` | Range map. |
| `app/remote.py` | Running the solver on another machine over ssh, with mpiexec or Slurm. |
| `remote.example.ini` | Example settings for `--remote`. |
| `app/timers.py` | Timers that survive system clock changes. Use these rather than Tk's `after()`, which freezes if the clock steps backwards. |

The solver uses up to 8 threads, each pinned to its own CPU. Set `OMP_NUM_THREADS` to change the number of threads, or `OMP_PLACES` to choose your own placement.

To run the tests, from this folder:

```bash
make -C solver
make -C solver mpi    # optional: also tests the MPI solver, which needs libopenmpi-dev
/usr/bin/python3 -s -m unittest discover tests
```

## Credits

Extracted from [Wee Archie](https://github.com/EPCCed/wee_archie), the EPCC outreach supercomputer. The original demo framework was written by Gordon Gibb and Alistair Grant, the CFD demo by Gordon Gibb and the artwork by Mirren White. Kara Moraw added enhancements under a PRACE Summer of HPC 2017 visit.

Licensed under the licence of the original code: see `LICENSE`.

The logo on the take-off screen is that of [CAKE](https://cake.ac.uk/) (Computational Abilities Knowledge Exchange).
