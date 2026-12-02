"""Exercise sealed Python imports at the real B0 offline role and pilot boundaries."""

import argparse
import ast
import errno
import importlib
import importlib.resources
import json
import os
import resource
import shutil
import subprocess
import sys
import time
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
sys.path.insert(0, str(HERE))
from sealed_python import (  # noqa: E402
    REQUIRED_SEALS,
    ProjectFinder,
    SealedProject,
    build_zip,
    is_project_name,
    sealed_descriptor,
    sha,
)

PLAN_PATH = HERE / "plan.json"
PLAN = json.loads(PLAN_PATH.read_bytes())
TREE = Path(PLAN["candidate"])
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
OUTPUT = CACHE / "b0-sealed-import-runtime-01"
RUN = CACHE / "b0-sensor-frame-freeze-native-01"
COLD = CACHE / "b0-sensor-frame-freeze-native-check-02"
ORIGINAL_LAUNCHER = HERE.parent / "round-proposal-b0-sensor-frame-freeze-native-20261203"
ORIGINAL_TRANSPORT = (
    HERE.parent
    / "round-proposal-b0-single-native-admission-20261202/sol-request-budget-candidate.py"
)
MANIFEST = PLAN["candidate_python_file_sha256"]
NOMINAL = RUN / "nominal/probe"
PILOT_NAME = "cloud_edge_robot_arm.research.pilot_worker"
PILOT_PATH = "src/cloud_edge_robot_arm/research/pilot_worker.py"
MUTATED_SOURCE = b"\n__b0_isolated_source_replacement__ = True\n"


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")


def reject_network(event, _args):
    if event in {"socket.connect", "socket.sendto", "socket.getaddrinfo"}:
        raise PermissionError("network prohibited in this source-load experiment")


def verify_inputs():
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    assert head == PLAN["head"]
    for name, expected in PLAN["input_sha256"].items():
        assert sha((ROOT / name).read_bytes()) == expected, name
    paths = list((TREE / "src/cloud_edge_robot_arm").rglob("*.py")) + list(
        (TREE / "scripts").rglob("*.py")
    )
    assert len(paths) == len(MANIFEST) == 570
    assert {path.relative_to(TREE).as_posix() for path in paths} == MANIFEST.keys()
    for path in paths:
        assert sha(path.read_bytes()) == MANIFEST[path.relative_to(TREE).as_posix()]


def clock():
    return time.monotonic_ns(), time.thread_time_ns()


def elapsed(started):
    return {
        name: now - before
        for name, now, before in zip(("wall_ns", "thread_cpu_ns"), clock(), started, strict=True)
    }


def offline_endpoint():
    source = ast.parse(ORIGINAL_TRANSPORT.read_bytes())
    (address,) = (
        ast.literal_eval(node.value)
        for node in source.body
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "BASE_URL" for target in node.targets)
    )
    return address


def run_child(argv, *, fd=None, trace=None):
    mode = argv[0]
    label = "-".join(argv[:2])
    command = [sys.executable, "-I", "-B", str(Path(__file__)), *argv]
    if fd is not None:
        command += ["--fd", str(fd)]
    if trace is not None:
        command = [
            "/usr/bin/strace",
            "-qq",
            "-f",
            "-e",
            "trace=open,openat,openat2",
            "-o",
            str(trace),
            *command,
        ]
    started = clock()
    with (OUTPUT / f"{label}.stdout").open("xb") as stdout:
        with (OUTPUT / f"{label}.stderr").open("xb") as stderr:
            with subprocess.Popen(
                command,
                cwd=TREE,
                stdout=stdout,
                stderr=stderr,
                pass_fds=() if fd is None else (fd,),
            ) as process:
                code = process.wait(timeout=60)
                pid = process.pid
    write(
        OUTPUT / f"{label}.exit.json", {"stage": mode, "exit": code, "pid": pid, **elapsed(started)}
    )
    assert code == 0, (label, code)


def measure_core(tree, *, honest_file, expected_refusal):
    from scripts import probe_rgbd_roles as probe

    from cloud_edge_robot_arm.research import pilot_worker
    from cloud_edge_robot_arm.research.freeze_evidence import verify_role_probe_evidence
    from cloud_edge_robot_arm.simulation.config import SimulatorConfig
    from cloud_edge_robot_arm.vision.model_resolver import (
        ModelConfigSnapshot,
        resolve_visual_planner,
    )
    from cloud_edge_robot_arm.vision.role_models import (
        RoleModelBundle,
        RoleProviderSnapshot,
        cloud_request_settings,
    )
    from cloud_edge_robot_arm.vision.runtime_binding import RoleRuntimeBinding
    from cloud_edge_robot_arm.vision.worker_owner import pin_worker_source_inventory

    started = clock()
    registration = read(RUN / "native/registration.json")
    scene = pilot_worker.SceneSpec.model_validate(registration["scene"])
    model_file = tree / "assets/robots/franka_panda/scene.xml"
    simulator = SimulatorConfig(
        seed=scene.seed, model_path=str(model_file), domain_randomization=False
    )
    xml, scenario = pilot_worker.compile_pilot_scene(scene, simulator)
    assert sha(xml.encode()) == registration["scene_xml_sha256"]
    entry_time = elapsed(started)

    verified = verify_role_probe_evidence(NOMINAL)
    assert verified["available"] and verified["scope"] == "NOMINAL_PROBE_ONLY"
    report = verified["report"]
    raw_bundle = report["bundle"]
    cloud = RoleProviderSnapshot(**raw_bundle["cloud_snapshot"])
    bundle = RoleModelBundle(
        cloud,
        raw_bundle["edge_provider_id"],
        raw_bundle["edge_provider_hash"],
        raw_bundle["device_pipeline_hash"],
    )
    assert bundle.digest() == registration["bundle_hash"]
    basis = dict(
        edge_snapshot=RoleProviderSnapshot(**report["edge_snapshot"]),
        device_source_hashes=report["device_source_hashes"],
        edge_policy=report["edge_policy"],
    )
    binding = RoleRuntimeBinding(bundle, **basis, root=tree)
    settings = report["request_settings"]
    configuration = ModelConfigSnapshot(
        provider=settings["provider"],
        model=settings["model"],
        endpoint=offline_endpoint(),
        weight_digest=settings["weight_digest"],
        quantization=settings["quantization"],
        image_size=tuple(settings["image_size"]),
        generation_parameters=settings["generation_parameters"],
        timeout_s=settings["timeout_s"],
        coordinate_system=settings["coordinate_system"],
        grasp_profile=settings["grasp_profile"],
    )
    planner = resolve_visual_planner(
        configuration, chat_path=settings["chat_path"], allow_paid=True
    )
    planner.role_snapshot = cloud
    planner.role_config_version = settings["config_version"]
    assert not planner._api_key
    assert cloud_request_settings(planner) == settings
    binding.validate(planner)

    top_level = {}
    if honest_file:
        default_binding = RoleRuntimeBinding(bundle, **basis)
        assert default_binding.root != tree and probe.ROOT != tree
        top_level["default_worker_root_uses_logical_file"] = True
        top_level["nominal_source_fingerprints_missing_real_root"] = refused(
            probe.source_fingerprints, FileNotFoundError
        )
        top_level["default_role_binding_rejected"] = refused(
            lambda: default_binding.validate(planner), ValueError
        )
    else:
        config = probe.read_role_config(tree / "configs/research/ced_roles.yaml")
        assert probe.source_fingerprints() == cloud.source_hashes
        assert (
            probe._hash_sources(config["edge"]["source_paths"])
            == basis["edge_snapshot"].source_hashes
        )
        assert (
            probe._hash_sources(config["device"]["source_paths"]) == report["device_source_hashes"]
        )
        top_level["ambient_role_sizes"] = [15, 5, 13]

    inventory = read(RUN / "native/actual-worker-sources.json")
    started = clock()

    def verify_worker():
        return pin_worker_source_inventory(
            tree, inventory, required_paths=pilot_worker.PILOT_WORKER_SOURCE_PATHS
        )

    if expected_refusal:
        worker_refusal = refused(verify_worker, ValueError)
        assert worker_refusal == "current source bytes differ from registered source"
    else:
        assert dict(verify_worker()) == inventory and len(inventory) == 53
        worker_refusal = None
    return {
        "stable": {
            "scene_seed_for_offline_inputs": scene.seed,
            "compiled_xml_sha256": sha(xml.encode()),
            "scenario_sha256": sha(scenario.model_dump_json().encode()),
            "role_bundle_sha256": bundle.digest(),
            "role_validator": True,
            "worker_source_count": len(inventory),
            "worker_guard_refusal": worker_refusal,
            "worker_module": pilot_worker.__name__,
            "pilot_function_file": pilot_worker.compile_pilot_scene.__code__.co_filename,
            "pilot_disk_replacement_visible": hasattr(
                pilot_worker, "__b0_isolated_source_replacement__"
            ),
            "roots": top_level,
        },
        "timing": {"pilot_compile": entry_time, "ordinary_worker_source_check": elapsed(started)},
    }


def refused(operation, error_type):
    try:
        operation()
    except error_type as error:
        return str(error)
    raise AssertionError(f"expected {error_type.__name__}")


def native_readonly():
    sys.path.insert(0, str(ORIGINAL_LAUNCHER))
    import run_native_successor as historical

    pilot = historical.parent
    previous = pilot.vector.old.bind_imports(TREE).previous
    manifest, source_checks = historical.historical_inputs()
    previous.NOMINAL = RUN / "nominal"
    qualified, (_planner, binding) = pilot.vector.old.checked_roles(
        previous,
        TREE,
        manifest | {"derived_bundle_hash": read(COLD / "cold-a.json")["bundle_hash"]},
    )
    assert binding.root == TREE
    assert qualified["inventory"] == read(RUN / "native/actual-worker-sources.json")
    pilot.nominal_identity(read(COLD / "cold-a.json"), RUN / "nominal")
    return {
        "worker_sources": len(qualified["inventory"]),
        "historical_inputs_checked": sum(map(len, source_checks.values())),
        "native_task_started": False,
    }


def source_loaded(tree, finder):
    modules = {}
    for name, module in tuple(sys.modules.items()):
        if is_project_name(name) and getattr(module, "__file__", None) is not None:
            origin = module.__spec__.origin
            if finder is None:
                path = Path(origin)
                assert path.is_relative_to(tree), (name, origin)
                modules[name] = {
                    "member": path.relative_to(tree).as_posix(),
                    "source_sha256": sha(path.read_bytes()),
                }
            else:
                matches = [row for row in finder.history if row["module"] == name]
                assert matches and matches[-1]["origin"] == origin, (name, origin)
                modules[name] = {
                    key: matches[-1][key] for key in ("member", "source_sha256", "origin")
                }
    return modules


def begin_child(tree):
    assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
    assert not any(is_project_name(name) for name in sys.modules)
    sys.addaudithook(reject_network)
    os.chdir(tree)
    sys.path[:0] = [str(tree / "src"), str(tree)]


def probe(args):
    tree = OUTPUT / "replaced" if args.label.startswith("mutated") else TREE
    begin_child(tree)
    started = clock()
    source = None
    finder = None
    if args.style != "ordinary":
        source = SealedProject(args.fd, MANIFEST, args.archive_sha)
        finder = ProjectFinder(source, tree, logical_file=args.style == "logical")
        finder.install()
    setup = elapsed(started)
    started = clock()
    outcome = measure_core(tree, honest_file=args.style == "honest", expected_refusal=tree != TREE)
    outcome["timing"]["core_entry_total"] = elapsed(started)
    if args.label == "logical-native":
        outcome["stable"]["native_readonly"] = native_readonly()
    observed = source_loaded(tree, finder)
    if finder is not None:
        assert (
            set(finder.audit_compile)
            == set(finder.audit_exec)
            == {row["origin"] for row in finder.history}
        )
        assert len(finder.history) == len(observed)
    outcome["stable"].update(
        {
            "modules": observed,
            "loader_audited": finder is not None,
            "cloud_requests": 0,
            "physical_steps": 0,
            "commands": 0,
            "jobs": 0,
            "external_python_files": [] if finder is None else sorted(finder.external_code),
            "archive_seals": None if source is None else REQUIRED_SEALS,
        }
    )
    outcome["timing"].update(
        {
            "archive_setup": setup,
            "max_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "module_wall_ns": {}
            if finder is None
            else {row["module"]: row["read_and_execute_wall_ns"] for row in finder.history},
        }
    )
    write(OUTPUT / f"{args.label}.json", outcome)


def control(args):
    tree = OUTPUT / "replaced"
    begin_child(tree)
    results = {}
    if args.label in ("descriptor", "wrong-generation", "missing-member"):
        result = refused(lambda: SealedProject(args.fd, MANIFEST, args.archive_sha), ValueError)
        assert (
            result
            == {
                "descriptor": "incomplete archive seal",
                "wrong-generation": "sealed archive generation mismatch",
                "missing-member": "sealed archive members differ from the source manifest",
            }[args.label]
        )
        results["descriptor_refused"] = result
    else:
        expected = MANIFEST | ({PILOT_PATH: "0" * 64} if args.label == "bad-source" else {})
        project = SealedProject(args.fd, expected, args.archive_sha)
        finder = ProjectFinder(project, tree, logical_file=True)
        if args.label == "preloaded":
            sys.modules[PILOT_NAME] = types.ModuleType(PILOT_NAME)
            results["preloaded_refused"] = refused(finder.install, ValueError)
        else:
            finder.install()
            if args.label == "bad-source":
                results["bad_hash_refused"] = refused(
                    lambda: importlib.import_module(PILOT_NAME), ValueError
                )
            else:
                # The native package exists on disk, with an extra unregistered module.
                sys.path.insert(0, str(OUTPUT / "shadow"))
                app = importlib.import_module("cloud_edge_robot_arm")
                assert not hasattr(app, "__b0_isolated_source_replacement__")
                results["third_party_shadow_ignored"] = True
                name = "cloud_edge_robot_arm.research.b0_unregistered_replacement"
                results["outside_inventory_refused"] = refused(
                    lambda: importlib.import_module(name), ModuleNotFoundError
                )
                spec = importlib.util.spec_from_file_location("b0_disk_alias", tree / PILOT_PATH)
                alias = importlib.util.module_from_spec(spec)
                results["manual_disk_alias_refused"] = refused(
                    lambda: spec.loader.exec_module(alias), ValueError
                )
                assert finder.refusals == [("compile", PILOT_PATH)]
                late = importlib.import_module(PILOT_NAME)
                assert not hasattr(late, "__b0_isolated_source_replacement__")
                assert importlib.reload(late) is late
                assert not hasattr(late, "__b0_isolated_source_replacement__")
                results["late_and_reload_sealed"] = (
                    sum(row["member"] == PILOT_PATH for row in finder.history) == 2
                )
                resource = importlib.resources.files("cloud_edge_robot_arm.research")
                refused(
                    lambda: resource.joinpath("pilot_worker.py").read_bytes(), FileNotFoundError
                )
                results["package_resource_requires_explicit_support"] = True
                results["disk_shadow_guard_refusals"] = finder.refusals
    write(OUTPUT / f"control-{args.label}.json", results)


def mutate_tree():
    tree = OUTPUT / "replaced"
    path = tree / PILOT_PATH
    data = path.read_bytes()
    assert sha(data) == MANIFEST[PILOT_PATH]
    replacement = path.with_suffix(".replacement")
    with replacement.open("xb") as stream:
        stream.write(data + MUTATED_SOURCE)
    os.replace(replacement, path)
    outsider = path.with_name("b0_unregistered_replacement.py")
    with outsider.open("xb") as stream:
        stream.write(MUTATED_SOURCE)
    shadow = OUTPUT / "shadow/cloud_edge_robot_arm/__init__.py"
    shadow.parent.mkdir(parents=True)
    with shadow.open("xb") as stream:
        stream.write(MUTATED_SOURCE)
    write(
        OUTPUT / "replacement.json",
        {
            "writer_pid": os.getpid(),
            "old": sha(data),
            "new": sha(path.read_bytes()),
            "unregistered": sha(outsider.read_bytes()),
        },
    )


def run():
    verify_inputs()
    OUTPUT.mkdir(mode=0o700)
    for label in ("a", "b"):
        run_child(["pack", label])
    archive = (OUTPUT / "archive-a.zip").read_bytes()
    assert archive == (OUTPUT / "archive-b.zip").read_bytes()
    digest = sha(archive)
    fd = sealed_descriptor(archive)
    arguments = ["--archive-sha", digest]
    try:
        try:
            os.pwrite(fd, b"x", 0)
        except PermissionError as error:
            assert error.errno == errno.EPERM
        else:
            raise AssertionError("sealed archive accepted an inherited write")
        run_child(["probe", "plain-a", "--style", "ordinary"])
        run_child(["probe", "honest", "--style", "honest", *arguments], fd=fd)
        run_child(["probe", "logical-a", "--style", "logical", *arguments], fd=fd)
        run_child(["probe", "logical-b", "--style", "logical", *arguments], fd=fd)
        run_child(["probe", "plain-b", "--style", "ordinary"])
        run_child(
            ["probe", "logical-native", "--style", "logical", *arguments],
            fd=fd,
            trace=OUTPUT / "logical-native.open.trace",
        )
        shutil.copytree(TREE, OUTPUT / "replaced")
        run_child(["mutate", "pilot"])
        run_child(["probe", "mutated-plain", "--style", "ordinary"])
        run_child(["probe", "mutated-sealed", "--style", "logical", *arguments], fd=fd)
        for label in ("runtime", "preloaded", "bad-source"):
            run_child(["control", label, *arguments], fd=fd)
        invalid = sealed_descriptor(archive, seal=False)
        try:
            run_child(["control", "descriptor", *arguments], fd=invalid)
        finally:
            os.close(invalid)
        wrong = sealed_descriptor(archive + b"x")
        try:
            run_child(["control", "wrong-generation", *arguments], fd=wrong)
        finally:
            os.close(wrong)
        smaller = build_zip(
            TREE, {name: sha for name, sha in MANIFEST.items() if name != PILOT_PATH}
        )
        missing = sealed_descriptor(smaller)
        try:
            run_child(["control", "missing-member", "--archive-sha", sha(smaller)], fd=missing)
        finally:
            os.close(missing)
    finally:
        os.close(fd)
    verify_inputs()


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("run", "pack", "probe", "control", "mutate"))
    parser.add_argument("label", nargs="?")
    parser.add_argument("--style", choices=("ordinary", "honest", "logical"))
    parser.add_argument("--fd", type=int)
    parser.add_argument("--archive-sha")
    args = parser.parse_args()
    sys.addaudithook(reject_network)
    if args.stage == "run":
        run()
    elif args.stage == "pack":
        with (OUTPUT / f"archive-{args.label}.zip").open("xb") as stream:
            stream.write(build_zip(TREE, MANIFEST))
    elif args.stage == "probe":
        probe(args)
    elif args.stage == "control":
        control(args)
    else:
        mutate_tree()


if __name__ == "__main__":
    main()
