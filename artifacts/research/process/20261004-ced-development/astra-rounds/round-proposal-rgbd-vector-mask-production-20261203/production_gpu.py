"""Exercise the frozen G3 capture on a verified export of the current product."""

import argparse
import os
import resource
import sys
from contextlib import contextmanager
from importlib import import_module
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import production_nominal as product  # noqa: E402

OLD = product.HERE.parent / "round-proposal-g3-renderer-realtime-discrimination-20261203"
GPU = product.RUN / "gpu"
SEED = 24120304


def assert_source_origin(source):
    for name, module in tuple(sys.modules.items()):
        if name == "cloud_edge_robot_arm" or name.startswith("cloud_edge_robot_arm."):
            assert Path(module.__file__).resolve().is_relative_to(source / "src"), name


@contextmanager
def render_study(source):
    assert Path.cwd() == source
    legacy = product.bind(source)
    manifest = product.source_manifest(legacy, source)
    sys.path.insert(0, str(OLD))
    pinned_paths = list(sys.path)
    probe = import_module("renderer_probe")
    motion = import_module("renderer_motion")
    profiler = import_module("profile_renderer")
    sys.path[:] = pinned_paths + [str(probe.prior.PARENT)]
    assert_source_origin(source)
    bridge, data, passive = probe.bridge, probe.data, probe.passive
    digest = bridge.sha
    assert digest(source / product.OBS) == manifest[product.OBS]

    def historical_digest(path):
        # Only an old plan's live-path pin reads the pre-change Git export.
        historical = product.BASE / product.OBS if path == product.ROOT / product.OBS else path
        return digest(historical)

    with (
        patch.multiple(
            bridge,
            sha=historical_digest,
            TREE=source,
            BASE=source / "assets/robots/franka_panda/scene.xml",
        ),
        patch.object(data, "TREE", source),
        patch.object(passive, "TREE", source),
    ):
        probe.check_pins()
        record, xml = passive.expected_registration()
        previous = bridge.read(probe.RUN / "registration.json")
        for key in ("camera", "marker", "compiled_overlay_sha256"):
            assert record[key] == previous[key], key
        assert (
            bridge.hashlib.sha256(xml.encode()).hexdigest() == previous["compiled_overlay_sha256"]
        )
        yield probe, motion, profiler, manifest
        assert_source_origin(source)


def qualify_pair(probe, source, manifest):
    bridge = probe.bridge
    folder = GPU / source.name
    for kind in ("software", "hardware"):
        record = bridge.read(folder / f"{kind}-binding.json")
        assert record["observation_sha256"] == manifest[product.OBS]
        assert record["capture_sha256"] == bridge.sha(folder / f"{kind}-zero/result.json")
        assert record["device_inventory_sha256"] == bridge.sha(GPU / "devices.json")
    return probe.compare(folder / "software-zero", folder / "hardware-zero")


def motion_study(probe, motion, manifest, stage, output):
    bridge = probe.bridge
    assert GPU.is_dir()
    previous = bridge.read(probe.RUN / "registration.json")
    assert previous["scenario"]["seed"] != SEED
    prior_checks = bridge.read(probe.RUN / "controls.json")
    assert all(prior_checks.values())
    nominal = bridge.read(product.RUN / "candidate-envelope.json")
    assert (
        nominal["source_sha256"] == manifest[product.OBS]
        and not nominal["baseline_report_accepted"]
    )
    comparison = qualify_pair(probe, product.NEXT, manifest)
    assert comparison == bridge.read(GPU / "next/comparison.json")
    registry = GPU / "registration.json"
    session = GPU / "session"

    class ProductionDisplay(motion.HardwareDisplay):
        def current_fingerprint(self):
            actual = probe.current_fingerprint("hardware", self.registered)
            expected = comparison["hardware_renderer"]
            for name in (
                "device",
                "gl_vendor",
                "renderer",
                "gl_version",
                "egl_vendor",
                "egl_version",
            ):
                assert actual[name] == expected[name], name
            return actual

    with patch.multiple(
        motion,
        RUN=GPU,
        SESSION=session,
        SEED=SEED,
        HardwareDisplay=ProductionDisplay,
        prerequisites=lambda: bridge.sha(GPU / "next/comparison.json"),
    ):
        runner = motion.register_runner()
        historical_registration = runner.registration

        def registration():
            record, xml = historical_registration()
            for key in ("assignment", "group"):
                record[key] = record[key].replace("24120303", str(SEED))
            record["scenario"]["scenario_id"] = record["scenario"]["scenario_id"].replace(
                "24120303", str(SEED)
            )
            record["excluded_ancestors"].append(previous["assignment"])
            record["sources"].update(
                {
                    "product_observation_sha256": manifest[product.OBS],
                    "product_manifest_sha256": nominal["manifest_sha256"],
                    "production_gpu.py": bridge.sha(Path(__file__)),
                }
            )
            return record, xml

        runner.registration = registration
        if stage == "register":
            assert not session.exists()
            bridge.write(registry, registration()[0])
        elif stage == "run":
            runner.execute(session, registry)
        else:
            assert bridge.read(registry) == registration()[0]
            received = bridge.read(session / "egl.json")
            assert (
                received["same_egl_device"]
                and received["device"] == comparison["hardware_renderer"]["device"]
            )
            probe.vendor_checks("hardware", received)
            scorer, fingerprint = motion.score_key_successor.actual_scorer()
            blind = GPU / "blind-open-cv.json"
            if stage == "decode":
                bridge.write(
                    blind, scorer.blind_decode(session / "blind", registration()[0]["marker"])
                )
            else:
                result = scorer.score(session, registry, blind)
                bridge.write(
                    output,
                    result
                    | {
                        "score_source": fingerprint,
                        "renderer": received,
                        "current_timing": motion.exclusive_timing(session),
                        "previous_gpu_timing": motion.exclusive_timing(probe.RUN / "session"),
                        "product_observation_sha256": manifest[product.OBS],
                    },
                )


def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    sys.addaudithook(product.deny_network)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage",
        choices=("enumerate", "zero", "compare", "profile", "register", "run", "decode", "score"),
    )
    parser.add_argument("--source", choices=("base", "next"), default="next")
    parser.add_argument("--device", choices=("software", "hardware"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    source = product.RUN / args.source
    with render_study(source) as (probe, motion, profiler, manifest):
        bridge = probe.bridge
        if args.stage == "enumerate":
            bridge.write(
                GPU / "devices.json", {"devices": probe.inventory()[0], "os": os.uname().release}
            )
        elif args.stage == "zero":
            registered = bridge.read(GPU / "devices.json")
            folder = GPU / source.name
            capture = folder / f"{args.device}-zero"
            probe.zero(args.device, registered, capture)
            bridge.write(
                folder / f"{args.device}-binding.json",
                {
                    "observation_sha256": manifest[product.OBS],
                    "capture_sha256": bridge.sha(capture / "result.json"),
                    "capture_source": str(
                        Path(
                            probe.MuJoCoCaptureSession.capture_with_instances.__code__.co_filename
                        ).resolve()
                    ),
                    "device_inventory_sha256": bridge.sha(GPU / "devices.json"),
                    "launcher_sha256": bridge.sha(Path(__file__)),
                },
            )
        elif args.stage == "compare":
            bridge.write(args.out, qualify_pair(probe, source, manifest))
        elif args.stage == "profile":
            with patch.object(probe, "RUN", GPU):
                profiler.profile(args.device, GPU / source.name / f"{args.device}-profile")
        else:
            assert source == product.NEXT
            motion_study(probe, motion, manifest, args.stage, args.out)


if __name__ == "__main__":
    main()
