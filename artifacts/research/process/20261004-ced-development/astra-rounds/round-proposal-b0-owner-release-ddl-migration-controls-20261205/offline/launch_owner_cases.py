"""Install the tested release in two distinct private tmpfs launch lifetimes."""

from contextlib import ExitStack
import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import time


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def saved(path, payload):
    with path.open("x") as stream:
        json.dump(payload, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


def installer(import_file):
    spec = importlib.util.spec_from_file_location("previous_frozen_sources", import_file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(args, all_files, capsule, seq, source_assembler):
    capsule.mkdir()
    runtime_data = capsule/"data"
    runtime_data.mkdir()
    previous_cfg = Path(read(args.role/"role-probe-report.json")["config_path"])
    assert previous_cfg == Path("/tmp/bigsmall-b0-role-current.UyQQ8c/role-runtime/configs/research/ced_roles.yaml")
    path_to_cfg = args.role_archive/"role-runtime/configs/research/ced_roles.yaml"
    assert digest(path_to_cfg) == digest(previous_cfg)
    here = Path(__file__).parent
    program = args.project/".venv/bin/python"
    cpu = 2 if 2 in os.sched_getaffinity(0) else min(os.sched_getaffinity(0))
    command = [
        "/usr/bin/taskset","-c",str(cpu),"/usr/bin/bwrap","--unshare-net","--unshare-user",
        "--disable-userns","--assert-userns-disabled","--unshare-pid","--uid","0","--gid","0",
        "--cap-drop","ALL","--new-session","--die-with-parent",
        "--ro-bind","/usr","/usr","--ro-bind","/etc","/etc","--symlink","usr/bin","/bin",
        "--symlink","usr/lib","/lib","--symlink","usr/lib64","/lib64","--proc","/proc",
        "--dev","/dev","--tmpfs","/tmp","--ro-bind",str(args.project/".venv"),str(args.project/".venv"),
        "--ro-bind",str(path_to_cfg),str(previous_cfg),
        "--ro-bind",str(args.role),"/nominal",
        "--ro-bind",str(args.inventory),"/control/prior-inventory.json",
        "--ro-bind",str(args.out/"release-files.json"),"/control/release-files.json",
        "--ro-bind",str(here/"probe_owner.py"),"/tools/probe_owner.py",
        "--ro-bind",str(here/"run_owner_cases.py"),"/tools/run_owner_cases.py",
        "--ro-bind",str(here/"schema_cases.py"),"/tools/schema_cases.py",
        "--bind",str(runtime_data),"/out","--size","67108864","--tmpfs","/release",
        "--clearenv","--setenv","PATH","/usr/bin:/bin","--setenv","HOME","/nonexistent",
        "--setenv","PYTHONPATH","/release/src:/release:/tools","--setenv","PYTHONDONTWRITEBYTECODE","1",
        "--setenv","OPENBLAS_NUM_THREADS","1","--setenv","OMP_NUM_THREADS","1",
    ]
    with ExitStack() as cleanup:
        passed = []
        for name, blob in sorted(all_files.items()):
            fd = os.memfd_create("owner-release-input", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
            cleanup.callback(os.close, fd)
            passed.append(fd)
            with os.fdopen(os.dup(fd),"wb") as out:
                out.write(blob)
            fcntl.fcntl(fd,fcntl.F_ADD_SEALS,source_assembler.SEALS)
            assert fcntl.fcntl(fd,fcntl.F_GET_SEALS)==source_assembler.SEALS
            assert os.pread(fd,len(blob)+1,0)==blob
            os.lseek(fd,0,os.SEEK_SET)
            command.extend(["--perms","0444","--file",str(fd),"/release/"+name])
        command.extend(["--remount-ro","/release","--remount-ro","/","--chdir","/release",
                        str(program),"-B","/tools/schema_cases.py","/out",seq])
        with (capsule/"stdout").open("xb") as out, (capsule/"stderr").open("xb") as err:
            started=time.monotonic_ns()
            process = subprocess.Popen(command, pass_fds=tuple(passed), stdin=subprocess.DEVNULL,
                                       stdout=out, stderr=err)
            try:
                process.wait(timeout=120)
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=5)
                saved(capsule/"host.json",dict(exit=process.returncode, host_pid=process.pid,
                                                started_ns=started,finished_ns=time.monotonic_ns(),
                                                cpu=cpu,source_files=len(all_files),order=seq))
            assert process.returncode==0, seq


def main():
    os.umask(0o077)
    p=argparse.ArgumentParser()
    for name in ("tree","project","installer","prior-files","inventory","role-archive","plan","out"):
        p.add_argument("--"+name,required=True,type=Path)
    p.add_argument("--orders",default="AB,BA")
    args=p.parse_args()
    args.role=args.role_archive/"role-evidence/nominal/probe"
    for name,expected in read(args.plan)["sha256"].items():
        assert digest(args.project/name) == expected, name
    args.out.mkdir(mode=0o700)
    source_assembler=installer(args.installer)
    all_files=source_assembler.frozen_sources(args.tree)
    manifest={k:hashlib.sha256(value).hexdigest() for k,value in all_files.items()}
    assert manifest == read(args.prior_files)
    saved(args.out/"release-files.json",manifest)
    saved(args.out/"program.json",{p.name:digest(p) for p in Path(__file__).parent.glob("*.py")})
    for seq in args.orders.split(","):
        assert seq in ("AB","BA")
        run(args,all_files,args.out/seq,seq,source_assembler)


if __name__=="__main__":
    main()
