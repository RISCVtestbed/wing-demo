"""Running the solver on another machine over ssh, with mpiexec or through Slurm.

The settings come from an ini file, see remote.example.ini. Each run sends one
script to the remote machine with `ssh host bash -l -s`. The script makes a
folder for the run, writes the solver's config there and runs the solver. When
the solver has finished it writes a marker line and then the solver's output
file to stdout, which is saved locally, and removes the folder.

Nothing is copied with scp, so only ssh is needed, and the marker means that
anything a login script prints doesn't spoil the results.
"""
import configparser
import inspect
import shlex
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path

from simulation import Results

DEFAULT_CONFIG = Path.home() / ".config" / "wing-demo" / "remote.ini"

LAUNCHERS = ("mpiexec", "slurm")
MARKER = b"=== WING-DEMO RESULTS ===\n"
OUTPUT_FILE = "potential.dat"
LOG_LINES = 20

# ssh processes stopping cancelled runs, kept so that they can be reaped
cancelling = []


class RemoteSettings:
    """Where and how to run the solver. Read from the [remote] section of an ini file."""

    def __init__(
        self,
        host,
        solver,
        launcher="mpiexec",
        processes=1,
        threads=8,
        directory="wing-demo-runs",
        setup="",
        launch=None,
        mpiexec_options="",
        sbatch_options="",
        ssh="ssh",
        ssh_options="-o BatchMode=yes",
    ):
        if launcher not in LAUNCHERS:
            raise ValueError(f"launcher must be one of {', '.join(LAUNCHERS)}, not {launcher!r}")
        self.host = host
        self.solver = solver
        self.launcher = launcher
        self.processes = int(processes)
        self.threads = int(threads)
        self.directory = directory
        self.setup = setup
        if mpiexec_options and launcher != "mpiexec":
            raise ValueError("mpiexec_options only works with launcher = mpiexec")
        if launch is None:
            launch = "mpiexec -n {processes}" if launcher == "mpiexec" else "srun"
        # Options such as --hostfile go after the launch command, before the solver
        launch = f"{launch} {mpiexec_options}".strip()
        self.launch = launch.format(processes=self.processes, threads=self.threads)
        self.sbatch_options = sbatch_options
        self.ssh = ssh
        self.ssh_options = ssh_options

    @classmethod
    def load(cls, path):
        parser = configparser.ConfigParser(interpolation=None)
        if not parser.read(path):
            raise FileNotFoundError(f"Can't read the remote settings in {path}")
        if "remote" not in parser:
            raise ValueError(f"{path} has no [remote] section")
        section = dict(parser["remote"])
        for required in ("host", "solver"):
            if not section.get(required):
                raise ValueError(f"{path} must give a {required}")
        unknown = set(section) - set(inspect.signature(cls).parameters)
        if unknown:
            raise ValueError(f"{path} has unknown settings: {', '.join(sorted(unknown))}")
        return cls(**section)

    def ssh_command(self):
        """Runs a bash login shell on the remote machine that reads its script from stdin."""
        return [*shlex.split(self.ssh), *shlex.split(self.ssh_options), self.host, "bash", "-l", "-s"]

    def description(self):
        return f"Slurm on {self.host}" if self.launcher == "slurm" else self.host


def run_script(settings, name, config):
    """Script that runs the solver in a new folder and writes the results to stdout.

    Everything is inside a function, so that bash has read the whole script
    before anything runs that might read stdin, such as mpiexec.
    """
    folder = f"{settings.directory}/{name}"
    if settings.launcher == "slurm":
        run = f"""\
    cat > job.sh <<'WING_DEMO_EOF'
#!/bin/bash
export OMP_NUM_THREADS={settings.threads}
# srun no longer passes on sbatch's --cpus-per-task by itself
export SRUN_CPUS_PER_TASK=$SLURM_CPUS_PER_TASK
{settings.launch} {settings.solver}
WING_DEMO_EOF
    # --wait makes sbatch return when the job ends, with the job's exit code
    sbatch --wait --quiet --job-name={name} --output=solver.log --chdir="$PWD" \\
        --ntasks={settings.processes} --cpus-per-task={settings.threads} {settings.sbatch_options} job.sh
    status=$?"""
    else:
        run = f"""\
    export OMP_NUM_THREADS={settings.threads}
    {settings.launch} {settings.solver} > solver.log 2>&1 &
    echo $! > pid
    wait $!
    status=$?"""

    return f"""\
wing_demo_run() {{
    set -e
{indent(settings.setup)}
    mkdir -p {folder}
    cd {folder}
    cat > config.txt <<'WING_DEMO_EOF'
{config.rstrip()}
WING_DEMO_EOF
    set +e
{run}
    if [ $status -eq 0 ] && [ -f {OUTPUT_FILE} ]; then
        printf '%s' {shlex.quote(MARKER.decode())}
        cat {OUTPUT_FILE}
    else
        echo "Solver failed ($status) on $(hostname):" >&2
        tail -n {LOG_LINES} solver.log >&2
    fi
    cd ..
    rm -rf {name}
    return $status
}}
wing_demo_run < /dev/null
"""


def cancel_script(settings, name):
    """Script that stops a run, wherever it has got to, and removes its folder."""
    folder = f"{settings.directory}/{name}"
    stop = f"scancel --name={name}" if settings.launcher == "slurm" else "[ -f pid ] && kill $(cat pid)"
    return f"""\
wing_demo_cancel() {{
{indent(settings.setup)}
    cd {folder} || return 0
    {stop}
    cd ..
    rm -rf {name}
}}
wing_demo_cancel < /dev/null > /dev/null 2>&1
"""


def indent(text):
    return "\n".join("    " + line for line in text.strip().splitlines()) or "    :"


def start_ssh(settings, script, stdout, stderr):
    process = subprocess.Popen(settings.ssh_command(), stdin=subprocess.PIPE, stdout=stdout, stderr=stderr)
    try:
        process.stdin.write(script.encode())
        process.stdin.close()
    except BrokenPipeError:
        pass  # ssh has already failed, and says why on stderr
    return process


class RemoteSolverRun:
    """Runs the solver on another machine. Has the same interface as simulation.SolverRun."""

    def __init__(self, settings, config):
        self.settings = settings
        self.name = f"wing-demo-{uuid.uuid4().hex[:12]}"
        self.workdir = Path(tempfile.mkdtemp(prefix="wing-demo-"))
        self.stdout = open(self.workdir / "remote.out", "wb")
        self.stderr = open(self.workdir / "remote.log", "wb")
        self.process = start_ssh(settings, run_script(settings, self.name, config), self.stdout, self.stderr)

    def finished(self):
        return self.process.poll() is not None

    def results(self):
        """Returns the results and removes the temporary files."""
        try:
            self.stdout.close()
            self.stderr.close()
            if self.process.returncode != 0:
                log = (self.workdir / "remote.log").read_text(errors="replace").strip()
                raise RuntimeError(
                    f"Remote run on {self.settings.host} failed ({self.process.returncode}):\n{log[-800:]}"
                )
            data = (self.workdir / "remote.out").read_bytes()
            start = data.find(MARKER)
            if start < 0:
                raise RuntimeError(f"No results came back from {self.settings.host}")
            (self.workdir / OUTPUT_FILE).write_bytes(data[start + len(MARKER) :])
            return Results(self.workdir / OUTPUT_FILE)
        finally:
            self.cleanup()

    def cleanup(self):
        if self.process.poll() is None:
            # Closing ssh doesn't stop the solver, so stop it on the remote machine.
            # Don't wait for that, so that the app can close straight away.
            self.process.kill()
            self.process.wait()
            cancelling[:] = [process for process in cancelling if process.poll() is None]
            cancelling.append(
                start_ssh(self.settings, cancel_script(self.settings, self.name), subprocess.DEVNULL, subprocess.DEVNULL)
            )
        self.stdout.close()
        self.stderr.close()
        shutil.rmtree(self.workdir, ignore_errors=True)
