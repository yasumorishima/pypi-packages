"""Do the published packages still work with today's kaggle and signate commands?

Runs the packages installed from PyPI. Where they call `kaggle` or `signate`, they get the real
command with its network replaced (real_cli.py): kaggle reads the arguments and prints its output,
signate only reads the arguments. Never submits, never logs in.

    pip install -U kaggle signate pyyaml packaging kaggle-notebook-deploy kaggle-wandb-sync signate-deploy
    python cli_check/check.py

signate-wandb-sync is not here: it does not call either command.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from importlib.metadata import version
from pathlib import Path

from packaging.version import Version

HERE = Path(__file__).resolve().parent
NAMES = ["kaggle", "signate", "kaggle-notebook-deploy", "kaggle-wandb-sync", "signate-deploy"]
CHECKS = []


def check(package):
    def add(f):
        CHECKS.append((package, f.__doc__, f))
        return f
    return add


class Box:
    """An empty folder with `kaggle` and `signate` on PATH, and no real account in sight."""

    def __init__(self, root):
        self.dir, self.state = root / "work", root / "state"
        bin_dir = root / "bin"
        for d in (self.dir, self.state, bin_dir):
            d.mkdir()
        for tool in ("kaggle", "signate"):
            f = bin_dir / tool
            f.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{HERE / "real_cli.py"}" {tool} "$@"\n')
            f.chmod(0o755)
        path = os.pathsep.join([str(bin_dir), str(Path(sys.executable).parent), os.environ["PATH"]])
        self.env = {"PATH": path, "HOME": str(root), "CLI_CHECK_DIR": str(self.state), "LANG": "C.UTF-8",
                    "KAGGLE_USERNAME": "me", "KAGGLE_KEY": "0" * 32, "KAGGLE_CONFIG_DIR": str(root)}

    def run(self, cmd, code=0, env=None):
        p = subprocess.run(cmd, cwd=self.dir, env={**self.env, **(env or {})}, stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=40)
        out = p.stdout + p.stderr
        assert p.returncode == code, f"`{' '.join(map(str, cmd))[:200]}` ended with {p.returncode}:\n{out[-1500:]}"
        return out

    def noted(self, file, start, times):
        f = self.state / file
        every = [json.loads(line) for line in f.read_text().splitlines()] if f.exists() else []
        got = [c for c in every if c[:len(start)] == list(start)]
        assert len(got) == times, f"expected {times} x `{' '.join(start)}` in {file}, got: {every}"

    def reached(self, *start, times=1):
        self.noted("calls.txt", start, times)

    def pushed(self):
        """The push was accepted, and it really sent the notebook (exit code 0 alone does not say so)."""
        self.noted("calls.txt", ["kaggle", "kernels", "push"], 1)
        self.noted("requests.txt", ["SaveKernel"], 1)

    def notebook(self, slug):
        d = self.dir / slug
        d.mkdir()
        (d / "nb.ipynb").write_text(json.dumps({"cells": [], "metadata": {}, "nbformat": 4, "nbformat_minor": 5}))
        (d / "kernel-metadata.json").write_text(json.dumps({
            "id": f"me/{slug}", "title": slug, "code_file": "nb.ipynb", "language": "python",
            "kernel_type": "notebook", "is_private": "true", "enable_gpu": "false", "enable_tpu": "false",
            "enable_internet": "false",
            "dataset_sources": [], "competition_sources": ["titanic"], "kernel_sources": []}))
        return slug

    def workflow_steps(self, name, inputs):
        """Run the steps of a generated workflow that call kaggle or signate."""
        import yaml

        def fill(text):
            text = re.sub(r"\$\{\{\s*inputs\.(\w+)\s*\}\}", lambda m: inputs[m[1]], str(text))
            return re.sub(r"\$\{\{.*?\}\}", "dummy", text)

        jobs = yaml.safe_load((self.dir / ".github/workflows" / name).read_text(encoding="utf-8"))["jobs"]
        ran = 0
        for step in (s for job in jobs.values() for s in job["steps"]):
            if re.search(r'^\s*(kaggle|signate) |"(kaggle|signate)",', step.get("run", ""), re.M):
                self.run(["bash", "-e", "-c", fill(step["run"])], env={k: fill(v) for k, v in step.get("env", {}).items()})
                ran += 1
        assert ran, f"no step in {name} calls kaggle or signate"


@check("all")
def newest(box):
    """the newest versions are the ones installed"""
    # pip quietly picks an older version when dependencies conflict; the checks below would then prove little
    old = []
    for name in NAMES:
        for wait in (5, 15, None):
            try:
                with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/json", timeout=20) as r:
                    latest = json.load(r)["info"]["version"]
                break
            except OSError:
                if wait is None:
                    raise
                time.sleep(wait)
        if Version(version(name)) < Version(latest):
            old.append(f"{name} {version(name)} is installed, but {latest} is on PyPI")
    assert not old, "\n".join(old)


@check("kaggle-notebook-deploy")
def deploy_push(box):
    """push --wait: pushes and sees the notebook finish"""
    out = box.run(["kaggle-notebook-deploy", "push", box.notebook("demo-nb"), "--wait"])
    assert "Kernel completed successfully" in out, out
    box.pushed()


@check("kaggle-notebook-deploy")
def deploy_push_fails(box):
    """push --wait: shows the log of a notebook that failed"""
    out = box.run(["kaggle-notebook-deploy", "push", box.notebook("broken-nb"), "--wait"], code=1)
    assert "hello from the kernel" in out and "boom" in out, out


@check("kaggle-notebook-deploy")
def deploy_workflow(box):
    """init-repo: the generated workflow pushes"""
    box.run(["kaggle-notebook-deploy", "init-repo"])
    files = [f.name for f in (box.dir / ".github/workflows").iterdir()]
    assert len(files) == 1, files
    box.workflow_steps(files[0], {"notebook_dir": box.notebook("demo-nb")})
    box.pushed()


@check("kaggle-wandb-sync")
def sync_push(box):
    """push"""
    box.run(["kaggle-wandb-sync", "push", box.notebook("demo-nb")])
    box.pushed()


@check("kaggle-wandb-sync")
def sync_poll(box):
    """poll: sees a finished notebook, and shows the log of a failed one"""
    assert "COMPLETE" in box.run(["kaggle-wandb-sync", "poll", "me/demo-nb"])
    out = box.run(["kaggle-wandb-sync", "poll", "me/broken-nb"], code=1)
    assert "hello from the kernel" in out and "boom" in out, out


@check("kaggle-wandb-sync")
def sync_output(box):
    """output: downloads the notebook's log"""
    box.run(["kaggle-wandb-sync", "output", "me/demo-nb"])
    box.reached("kaggle", "kernels", "output")
    assert list(box.dir.rglob("demo-nb.log")), "demo-nb.log was not downloaded"


@check("kaggle-wandb-sync")
def sync_score(box):
    """run: records the score of a new submission when 20 are already listed"""
    (box.dir / "wandb-metadata.json").write_text(json.dumps({"entity": "me", "project": "p", "run_id": "r"}))
    code = """
import sys, types
got = {}
run = types.SimpleNamespace(summary=got, url="")
sys.modules["wandb"] = types.SimpleNamespace(Api=lambda: types.SimpleNamespace(run=lambda path: run))
from kaggle_wandb_sync._utils import wait_and_record_score
wait_and_record_score("kaggle", "titanic", ".", poll_interval=0, max_attempts=3)
assert got.get("kaggle_score") == 0.77, got
"""
    box.run([sys.executable, "-c", code])


@check("signate-deploy")
def signate_workflows(box):
    """init-repo: the generated workflows download and submit"""
    comp = box.dir / "comp"
    comp.mkdir()
    (comp / "submission.csv").write_text("id,y\n1,0\n")
    (comp / "signate-config.json").write_text(json.dumps({"task_key": "t1", "file_keys": {"train.csv": "f1"}}))
    box.run(["signate-deploy", "init-repo"])
    inputs = {"competition_dir": "comp", "memo": "first try"}
    box.workflow_steps("signate-submit.yml", inputs)
    box.workflow_steps("signate-download.yml", inputs)
    box.reached("signate", "submit")
    box.reached("signate", "download", times=2)


@check("signate-deploy")
def signate_lists(box):
    """competition-list, task-list, file-list"""
    box.run(["signate-deploy", "competition-list"])
    box.run(["signate-deploy", "task-list", "c1"])
    box.run(["signate-deploy", "file-list", "t1"])
    for name in ("competition-list", "task-list", "file-list"):
        box.reached("signate", name)


@check("signate-deploy")
def signate_token(box):
    """setup-token: asks signate for a token"""
    # no login happens, so there is no token file to read afterwards and the command ends with 1
    box.run(["signate-deploy", "setup-token", "--email", "me@example.com"], code=1)
    box.reached("signate", "token")


def run(item):
    package, what, f = item
    with tempfile.TemporaryDirectory() as d:
        try:
            f(Box(Path(d)))
            return True, f"- ok: `{package}` {what}"
        except Exception as e:  # report every check, not only the first that fails
            detail = (str(e) or repr(e)).replace("```", "'''")
            return False, f"- **FAILED**: `{package}` {what}\n\n```text\n{detail}\n```\n"


def main():
    lines = ["Versions: " + ", ".join(f"{n} {version(n)}" for n in NAMES), ""]
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(run, CHECKS))
    failed = sum(not ok for ok, _ in results)
    lines += [text for _, text in results] + ["", f"{len(CHECKS) - failed} of {len(CHECKS)} checks passed."]
    report = "\n".join(lines) + "\n"
    print(report)
    for path in (os.environ.get("GITHUB_STEP_SUMMARY"), os.environ.get("REPORT")):
        if path:
            with open(path, "a", encoding="utf-8") as out:
                out.write(report)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
