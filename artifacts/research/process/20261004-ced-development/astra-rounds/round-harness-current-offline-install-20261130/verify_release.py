"""Verify one committed Harness distribution with no network or model credentials."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import zipfile

HERE = Path(__file__).resolve().parent
REPO = Path.cwd()
PLAN = json.loads((HERE / "plan.json").read_bytes())
BASE = PLAN["baseline"]
HOUSE = Path(PLAN["wheelhouse"])
OUT = Path(sys.argv[1]).resolve()
OUT.mkdir(exist_ok=False)
for name in ("home", "logs", "cwd", "export", "dist"):
    (OUT / name).mkdir()
ENV = dict(PATH=os.defpath, HOME=str(OUT / "home"), LANG="C.UTF-8", PIP_CONFIG_FILE=os.devnull,
           PIP_NO_INDEX="1", PIP_NO_CACHE_DIR="1", PIP_DISABLE_PIP_VERSION_CHECK="1",
           PIP_FIND_LINKS=HOUSE.as_uri(), PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1",
           SOURCE_DATE_EPOCH="315532800", GIT_CONFIG_NOSYSTEM="1", GIT_OPTIONAL_LOCKS="0")
checks = []


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run(name, args, expected=0):
    result = subprocess.run(args, cwd=OUT / "cwd", env=ENV, capture_output=True)
    for k in ("stdout","stderr"):
        (OUT / "logs" / f"{name}.{k}").write_bytes(getattr(result,k))
    checks.append(dict(name=name,code=result.returncode,stdout_sha256=digest(result.stdout)))
    if result.returncode != expected:
        raise RuntimeError(f"{name}: {result.returncode}, expected {expected}")
    return result.stdout


def manifest(directory):
    return {p.relative_to(directory).as_posix(): digest(p.read_bytes())
            for p in directory.rglob("*") if p.is_file()}


def main():
    assert os.environ["OUTER_NS"] != os.readlink("/proc/self/ns/net")
    assert {x.partition(":")[0].strip() for x in Path("/proc/net/dev").read_text().splitlines()[2:]} == {"lo"}
    for path, expected in PLAN["input_sha256"].items():
        assert digest((REPO / path).read_bytes()) == expected, path
    assert manifest(HOUSE) == PLAN["wheelhouse_sha256"]
    checkout = OUT / "checkout"
    run("clone", ["git","clone","--shared","--no-checkout",REPO,checkout])
    git = ["git","-C",checkout]
    run("sparse", [*git,"sparse-checkout","set","src","scripts","assets","configs"])
    run("checkout", [*git,"checkout","--detach",BASE])
    assert not run("clean", [*git,"status","--porcelain"])
    tar = OUT / "package.tar"
    run("archive", [*git,"archive","-o",tar,BASE,"--","README.md","src","pyproject.toml"])
    with tarfile.open(tar) as archive:
        archive.extractall(OUT / "export", filter="data")
    source_files = manifest(OUT / "export")
    assert source_files == {k:digest((checkout / k).read_bytes()) for k in source_files}
    # The source checkout is used read-only by the installed CLI.
    for directory, _, files in os.walk(checkout):
        if Path(directory).is_relative_to(checkout / ".git"):
            continue
        for name in files:
            path=Path(directory)/name
            if not path.is_symlink():
                path.chmod(path.stat().st_mode & ~0o222)
    for name in ("build","run"):
        run(name+"-venv",[sys.executable,"-m","venv",OUT / name])
        assert "include-system-site-packages = false" in (OUT/name/"pyvenv.cfg").read_text()
    build = OUT/"build/bin/python"
    python = OUT/"run/bin/python"
    cli = OUT/"run/bin/bigsmall-harness"
    run("build-tools",[build,"-m","pip","install","--report",OUT/"build-tools.json","setuptools>=75","wheel"])
    run("wheel",[build,"-m","pip","wheel","--no-deps","--no-build-isolation","-w",OUT/"dist",OUT/"export"])
    wheel, = (OUT/"dist").glob("*.whl")
    with zipfile.ZipFile(wheel) as z:
        expected = {k.removeprefix("src/"):v for k,v in source_files.items() if k.startswith("src/") and
                    (k.endswith(".py") or k.startswith("src/cloud_edge_robot_arm/harness/") and k.endswith(".json"))}
        assert all(digest(z.read(k)) == v for k,v in expected.items())
    run("install",[python,"-m","pip","install","--report",OUT/"install.json",wheel])
    run("pip-check",[python,"-m","pip","check"])
    location=Path(run("import",[python,"-I","-c","import cloud_edge_robot_arm;print(cloud_edge_robot_arm.__file__)"]).decode().strip())
    assert location.is_relative_to(OUT/"run")
    for sub in ("","validate","doctor","prepare","run-simulation","evidence"):
        run("help-"+(sub or "main"),[cli,*([sub] if sub else []),"--help"])
    version=run("version",[cli,"--version"]).decode().strip()
    assert json.loads(run("validate",[cli,"validate"]))["status"]=="VALIDATED"
    assert json.loads(run("doctor",[cli,"doctor"]))["status"]=="OFFLINE_READY"
    checked=json.loads(run("doctor-source",[cli,"doctor","--source-checkout",checkout]))["source"]
    assert checked["git_revision"]==BASE and all(digest((checkout/k).read_bytes())==v for k,v in checked["files"].items())
    episode=OUT/"episode"
    args=[cli,"prepare","--source-checkout",checkout,"--output",episode]
    assert json.loads(run("prepare",args))["status"]=="PREPARED"
    before=manifest(episode)
    first=json.loads(run("evidence",[cli,"evidence",episode]))
    assert "already exists" in json.loads(run("duplicate",args,2))["error"]
    assert before==manifest(episode)
    run("missing-checkout",[cli,"prepare","--source-checkout",OUT/"absent","--output",OUT/"missing-source-output"],2)
    invalid=OUT/"invalid.json"
    invalid.write_text('{"schema_version":"unknown"}')
    run("invalid-config",[cli,"validate","--config",invalid],2)
    copy=OUT/"altered"
    shutil.copytree(episode,copy)
    with (copy/"scene-assignment.json").open("ab") as f:
        f.write(b" ")
    assert "differs from manifest" in json.loads(run("tampered",[cli,"evidence",copy],2))["error"]
    assert first==json.loads(run("reread",[cli,"evidence",episode])) and before==manifest(episode)
    result=json.loads((episode/"result.json").read_bytes())
    assert result["status"]=="PREPARED" and result["physical_success"] is None
    assert result["physics_steps"]==result["executed_actions"]==result["model_calls"]==0
    raw=json.loads((episode/"source-hashes.json").read_bytes())["files"]
    assert all(digest((checkout/k).read_bytes())==v for k,v in raw.items())
    assert not run("still-clean",[*git,"status","--porcelain"])
    def packages(file):
        return [{"name":x["metadata"]["name"],"version":x["metadata"]["version"],
                 "sha256":x["download_info"]["archive_info"]["hashes"]["sha256"]} for x in json.loads((OUT/file).read_bytes())["install"]]
    summary=dict(revision=BASE, wheel=wheel.name,wheel_sha256=digest(wheel.read_bytes()),bytes=wheel.stat().st_size,
                 package_source_members=len(expected),build_packages=packages("build-tools.json"),
                 installed=packages("install.json"),source_files=raw,scene_sha256=before["scene-assignment.json"],
                 evidence_manifest_sha256=first["manifest_sha256"],evidence_files=first["file_count"],
                 python=sys.version.split()[0],version=version,stage=result["status"],physics_steps=0,
                 model_calls=0,executed_actions=0,physical_success=None,checks=checks)
    (OUT/"installation.public.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n")
    print(wheel.name,summary["wheel_sha256"],version,result["status"])


if __name__ == "__main__":
    main()
