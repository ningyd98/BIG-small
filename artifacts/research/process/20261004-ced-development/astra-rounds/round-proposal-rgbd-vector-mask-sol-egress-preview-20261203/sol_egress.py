"""Preview and constrain four fixed Sol requests from the registered synthetic scene."""

import argparse
import base64
import fcntl
import hashlib
import http.client
import io
import json
import os
import re
import struct
import sys
import time
import urllib.request
import zlib
from contextlib import ExitStack
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "round-proposal-rgbd-vector-mask-production-20261203"))
import production_nominal as product  # noqa: E402

EGRESS = product.RUN / "egress"
CONFIG = product.NEXT / "configs/research/ced_roles.yaml"
ENDPOINT = "https://api.openai.com/v1/chat/completions"
PNG_URI = "data:image/png;base64,"
TASK = "pick the red cube and place it in the green target region"
GENERATION = {"model": "gpt-6.2-sol", "reasoning_effort": "low", "max_completion_tokens": 4096}
AGENT = dict(urllib.request.OpenerDirector().addheaders)["User-agent"]


class PreviewComplete(Exception):
    """Stop the production serialization path at its first transport boundary."""


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def unique_pairs(members):
    result = dict(members)
    if len(result) != len(members):
        raise ValueError("duplicate JSON member")
    return result


def frozen_policy(legacy):
    historical = legacy.read(product.OLD_REPORT.parent / "attempt-00/request.raw")
    system = historical["messages"][0]["content"]
    schema = json.loads(system.split(" Schema: ", 1)[1], object_pairs_hook=unique_pairs)
    from cloud_edge_robot_arm.vision.planner import VisualDecision

    assert schema == VisualDecision.model_json_schema()
    return system, schema


def inspect_png(uri, mode):
    if not isinstance(uri, str) or not uri.startswith(PNG_URI):
        raise ValueError("image is outside the fixed inline PNG representation")
    encoded = uri.removeprefix(PNG_URI)
    raw = base64.b64decode(encoded, validate=True)
    if base64.b64encode(raw).decode() != encoded or not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("noncanonical PNG encoding")
    offset, chunks = 8, []
    while offset < len(raw):
        length, kind = struct.unpack_from(">I4s", raw, offset)
        end = offset + 8 + length
        expected = zlib.crc32(raw[offset + 4 : end])
        if struct.unpack_from(">I", raw, end)[0] != expected:
            raise ValueError("PNG chunk checksum differs")
        chunks.append(kind)
        offset = end + 4
    if chunks[0] != b"IHDR" or chunks[-1] != b"IEND" or set(chunks[1:-1]) != {b"IDAT"}:
        raise ValueError("PNG metadata or extra chunks are forbidden")
    with Image.open(io.BytesIO(raw)) as image:
        if (image.mode, image.size) != (mode, (320, 240)) or image.info:
            raise ValueError("unexpected media mode, geometry, or metadata")
        pixel_sha = sha(image.tobytes())
    return raw, {
        "mode": mode,
        "width": 320,
        "height": 240,
        "png_sha256": sha(raw),
        "pixel_sha256": pixel_sha,
    }


def inspect_body(raw, system):
    if not isinstance(raw, bytes) or not 0 < len(raw) < 2_000_000:
        raise ValueError("invalid body size or type")
    body = json.loads(raw, object_pairs_hook=unique_pairs)
    if (
        set(body) != GENERATION.keys() | {"messages", "response_format"}
        or any(body[key] != value for key, value in GENERATION.items())
        or body["response_format"] != {"type": "json_object"}
    ):
        raise ValueError("disallowed body fields or settings")
    expected_system, user = body["messages"]
    if (
        expected_system != {"role": "system", "content": system}
        or set(user) != {"role", "content"}
        or user["role"] != "user"
    ):
        raise ValueError("unapproved role or system text")
    instruction, rgb, depth = user["content"]
    if instruction != {"type": "text", "text": TASK}:
        raise ValueError("unapproved task text")
    images = []
    for part, mode in zip((rgb, depth), ("RGB", "L"), strict=True):
        if (
            set(part) != {"type", "image_url"}
            or part["type"] != "image_url"
            or set(part["image_url"]) != {"url"}
        ):
            raise ValueError("unexpected image payload")
        images.append(inspect_png(part["image_url"]["url"], mode))
    return images


def snapshot_planner(legacy, token=""):
    from cloud_edge_robot_arm.vision.model_resolver import (
        ModelConfigSnapshot,
        resolve_visual_planner,
    )

    snapshot = ModelConfigSnapshot(
        provider="openai_compatible",
        model=legacy.transport.MODEL,
        endpoint=legacy.transport.BASE_URL,
        weight_digest=None,
        quantization=None,
        image_size=(320, 240),
        generation_parameters=legacy.GENERATION,
        timeout_s=30,
        coordinate_system="normalized_1000",
        grasp_profile="mujoco_upright_box_v2",
    )
    return resolve_visual_planner(snapshot, api_key=token, allow_paid=True)


def preview(legacy, system, schema, output):
    from cloud_edge_robot_arm.cloud.planning.models import InitialPlanningRequest, SceneSummary
    from cloud_edge_robot_arm.simulation.config import SimulatorConfig
    from cloud_edge_robot_arm.vision.capture import MuJoCoCaptureSession

    config = legacy.probe.read_role_config(CONFIG)
    assert config["probe"] == {
        "scenario_id": "S01_NORMAL_STATIC",
        "seed": 0,
        "instruction": TASK,
        "warm_runs": 3,
    }
    simulator = SimulatorConfig(
        camera_width=320,
        camera_height=240,
        render_rgb=True,
        render_depth=True,
        domain_randomization=False,
        seed=0,
    )
    asset = Path(simulator.model_path).resolve(strict=True)
    assert asset == product.NEXT / "assets/robots/franka_panda/scene.xml"
    assert os.environ["MUJOCO_GL"] == "egl" and os.environ["LIBGL_ALWAYS_SOFTWARE"] == "1"
    egl = legacy.load_local(
        "offline_preview_egl",
        product.PREVIOUS.parent / "round-proposal-g4-sol62-grasp-prefix-20261202/egl_probe.py",
    )
    egl.selected_software()
    planner = snapshot_planner(legacy)
    checked = []

    def capture_request(opener, request, data=None, timeout=None):
        assert (request.full_url, request.get_method(), data, timeout) == (
            ENDPOINT,
            "POST",
            None,
            30.0,
        )
        assert dict(request.header_items()) == {"Content-type": "application/json"}
        assert all(
            not handler.proxies
            for handler in opener.handlers
            if isinstance(handler, urllib.request.ProxyHandler)
        )
        checked.append(request.data)
        raise PreviewComplete

    output.mkdir(mode=0o700)
    records = []
    with ExitStack() as stack:
        for lock_file in legacy.LOCKS:
            lock = stack.enter_context(lock_file.open("rb"))
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        capture = stack.enter_context(MuJoCoCaptureSession(simulator))
        stack.enter_context(patch.object(urllib.request.OpenerDirector, "open", capture_request))
        fingerprints, episodes = [], set()
        for index in range(4):
            frame = capture.capture_with_instances()
            obs = frame.observation
            assert obs.source == "mujoco_camera" and obs.scene_id == config["probe"]["scenario_id"]
            assert tuple(frame.pass_state_hashes) == (frame.physics_state_hash,) * 3
            assert (
                capture._backend.total_physics_steps == 0 and not capture._backend.command_records
            )
            episodes.add(obs.episode_id)
            fingerprints.append(frame.physics_state_hash)
            request = InitialPlanningRequest(
                request_id=f"cloud-role-probe-{index:02d}",
                user_instruction=TASK,
                scene=SceneSummary(scene_version=1, updated_at=datetime.now(UTC)),
                observation=obs,
            )
            try:
                planner.plan(request)
            except PreviewComplete:
                assert len(checked) == index + 1
            else:
                raise AssertionError("the preview did not stop at the production HTTP opener")
            raw = checked[index]
            images = inspect_body(raw, system)
            registered = (obs.rgb_png_base64, obs.depth_png_base64())
            for (media, _), expected in zip(images, registered, strict=True):
                assert media == base64.b64decode(expected, validate=True)
            slot = output / f"attempt-{index:02d}"
            slot.mkdir(mode=0o700)
            for name, payload in (
                ("request.raw", raw),
                ("synthetic-rgb.png", images[0][0]),
                ("synthetic-depth.png", images[1][0]),
            ):
                with (slot / name).open("xb") as stream:
                    stream.write(payload)
            records.append(
                {
                    "index": index,
                    "sha256": sha(raw),
                    "bytes": len(raw),
                    "images": [row[1] for row in images],
                }
            )
        assert len(set(fingerprints)) == len(episodes) == 1 and None not in episodes
        renderer = egl.current_fingerprint()["renderer"]
    legacy.write(
        output / "summary.json",
        {
            "endpoint": ENDPOINT,
            "http_method": "POST",
            "scene": config["probe"]["scenario_id"],
            "seed": 0,
            "rendered_asset_sha256": legacy.digest(asset),
            "renderer": renderer,
            "system_text": system,
            "user_text": TASK,
            "decision_schema": schema,
            "body_settings": GENERATION | {"response_format": {"type": "json_object"}},
            "physics_steps": 0,
            "commands": 0,
            "actual_cloud_requests": 0,
            "launcher_sha256": legacy.digest(Path(__file__)),
            "requests": records,
        },
    )


def verify_previews(legacy, system, schema):
    summaries = [
        legacy.read(EGRESS / label / "summary.json") for label in ("preview-a", "preview-b")
    ]
    assert summaries[0] == summaries[1]
    summary = summaries[0]
    assert summary["launcher_sha256"] == legacy.digest(Path(__file__))
    assert summary["system_text"] == system and summary["decision_schema"] == schema
    assert summary["endpoint"] == ENDPOINT and summary["actual_cloud_requests"] == 0
    assert [row["index"] for row in summary["requests"]] == list(range(4))
    for label in ("preview-a", "preview-b"):
        for row in summary["requests"]:
            folder = EGRESS / label / f"attempt-{row['index']:02d}"
            raw = (folder / "request.raw").read_bytes()
            assert (sha(raw), len(raw)) == (row["sha256"], row["bytes"])
            first, second = inspect_body(raw, system)
            assert [first[1], second[1]] == row["images"]
            assert (folder / "synthetic-rgb.png").read_bytes() == first[0]
            assert (folder / "synthetic-depth.png").read_bytes() == second[0]
    return summary


def guarded_budget(legacy, reviewed, system):
    class ReviewedBudget(legacy.NominalBudget):
        def _post(self, original, planner, path, body):
            self._local.authorization = f"Bearer {planner._api_key}"
            try:
                return super()._post(original, planner, path, body)
            finally:
                self._local.authorization = None

        def checked_body(self, raw):
            permit = getattr(self._local, "permit", None)
            if (
                permit is None
                or not 1 <= permit.number <= len(reviewed)
                or not isinstance(raw, bytes)
            ):
                self._reject("REVIEWED_BODY_NOT_ADMITTED")
            row = reviewed[permit.number - 1]
            if (sha(raw), len(raw)) != (row["sha256"], row["bytes"]):
                self._reject("REVIEWED_BODY_NOT_ADMITTED")
            try:
                if [item[1] for item in inspect_body(raw, system)] != row["images"]:
                    raise ValueError("different reviewed media")
            except (ValueError, TypeError, KeyError, OSError, struct.error):
                self._reject("REVIEWED_BODY_NOT_ADMITTED")

        def authorization(self):
            expected = getattr(self._local, "authorization", None)
            if not isinstance(expected, str) or not re.fullmatch(r"Bearer [!-~]+", expected):
                self._reject("REVIEWED_AUTHORIZATION_NOT_ADMITTED")
            return expected

        def _checked_opener(self, original, opener, request, data=None, timeout=None):
            if not isinstance(request, urllib.request.Request) or any(
                handler.proxies
                for handler in opener.handlers
                if isinstance(handler, urllib.request.ProxyHandler)
            ):
                self._reject("REVIEWED_OPENER_NOT_ADMITTED")
            self.checked_body(request.data)
            if dict(request.header_items()) != {
                "Content-type": "application/json",
                "Authorization": self.authorization(),
            }:
                self._reject("REVIEWED_OPENER_HEADERS_NOT_ADMITTED")
            return super()._checked_opener(original, opener, request, data, timeout)

        def _checked_request(
            self,
            original,
            connection,
            method,
            url,
            body=None,
            headers=None,
            *,
            encode_chunked=False,
        ):
            self.checked_body(body)
            expected = {
                "authorization": self.authorization(),
                "connection": "close",
                "content-length": str(len(body)),
                "content-type": "application/json",
                "host": legacy.transport.HOST,
                "user-agent": AGENT,
            }
            actual = (
                {} if headers is None else {key.lower(): value for key, value in headers.items()}
            )
            if actual != expected or len(headers) != len(actual):
                self._reject("REVIEWED_HTTP_HEADERS_NOT_ADMITTED")
            return super()._checked_request(
                original, connection, method, url, body, headers, encode_chunked=encode_chunked
            )

    return ReviewedBudget


def controls(legacy, summary, output):
    import copy

    reviewed, system = summary["requests"], summary["system_text"]
    budget_class = guarded_budget(legacy, reviewed, system)
    budget = budget_class(time.monotonic() + 120)
    test_token = "synthetic-offline-only"
    fixture = legacy.load_local(
        "egress_no_network_fixture", legacy.GUARD.with_name("verify-sol-request-budget.py")
    )
    denied = legacy.transport.RequestAdmissionError
    raws = [(EGRESS / "preview-a" / f"attempt-{n:02d}/request.raw").read_bytes() for n in range(4)]
    seen, checks = [], []

    def block(name, function, reason=None):
        fixture.refuse(function, denied, reason)
        assert not seen
        checks.append(name)

    def enclosed(raw):
        return urllib.request.Request(
            ENDPOINT,
            data=raw,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {test_token}"},
            method="POST",
        )

    def never(*_args, **_kwargs):
        raise AssertionError("an invalid request reached the lower network layer")

    raw = raws[0]
    transport = legacy.transport
    budget._local.authorization = f"Bearer {test_token}"
    budget._local.permit = transport.RequestPermit(1, sha(raw))
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def validate_open(request, via=opener):
        budget._local.permit.opener_entered = False
        return budget._checked_opener(never, via, request, timeout=30.0)

    def change_open(name, value):
        request = enclosed(raw)
        if name == "method":
            request.method = value
        else:
            request.full_url = value
        return validate_open(request)

    for name, url in {
        "host": "https://invalid.example/v1/chat/completions",
        "path": "https://api.openai.com/v1/models",
        "port": "https://api.openai.com:444/v1/chat/completions",
        "method": "GET",
    }.items():
        block(name, lambda name=name, url=url: change_open(name, url))
    proxy = urllib.request.build_opener(
        urllib.request.ProxyHandler({"https": "https://invalid.example/"})
    )
    block("proxy", lambda: validate_open(enclosed(raw), proxy), "REVIEWED_OPENER_NOT_ADMITTED")
    extra = enclosed(raw)
    extra.add_header("X-unreviewed", "test-only")
    block(
        "extra_opener_header", lambda: validate_open(extra), "REVIEWED_OPENER_HEADERS_NOT_ADMITTED"
    )

    def altered(change):
        document = json.loads(raw)
        change(document, document["messages"][1]["content"])
        return json.dumps(document).encode()

    media_buffer, unapproved_buffer = io.BytesIO(), io.BytesIO()
    with Image.new("RGB", (320, 240), "blue") as image:
        from PIL.PngImagePlugin import PngInfo

        metadata = PngInfo()
        metadata.add_text("comment", "offline-only")
        image.save(media_buffer, format="PNG", pnginfo=metadata)
        image.save(unapproved_buffer, format="PNG")
    annotated = PNG_URI + base64.b64encode(media_buffer.getvalue()).decode()
    unapproved_render = PNG_URI + base64.b64encode(unapproved_buffer.getvalue()).decode()
    modified = {
        "extra_key": altered(lambda body, _: body.update(source="local path")),
        "changed_system": altered(
            lambda body, _: body["messages"][0].update(content="offline test")
        ),
        "source_or_log_in_text": altered(
            lambda _, user: user[0].update(text="import os; offline test log")
        ),
        "third_image": altered(lambda _, user: user.append(copy.deepcopy(user[1]))),
        "remote_image": altered(
            lambda _, user: user[1]["image_url"].update(url="https://invalid.example/frame.png")
        ),
        "swapped_image_order": altered(lambda _, user: user.reverse()),
        "unreviewed_image_pixels": altered(
            lambda _, user: user[1]["image_url"].update(url=unapproved_render)
        ),
        "image_with_metadata": altered(lambda _, user: user[1]["image_url"].update(url=annotated)),
        "extra_body_bytes": raw + b" ",
        "duplicate_json_key": raw.replace(b'{"model":', b'{"model": "gpt-6.2-sol", "model":', 1),
    }
    for name, payload in modified.items():
        block(
            name,
            lambda payload=payload: validate_open(enclosed(payload)),
            "REVIEWED_BODY_NOT_ADMITTED",
        )
    headers = {
        "Authorization": f"Bearer {test_token}",
        "Connection": "close",
        "Content-Length": str(len(raw)),
        "Content-Type": "application/json",
        "Host": transport.HOST,
        "User-Agent": AGENT,
    }
    connection = http.client.HTTPSConnection(transport.HOST, 443)
    budget._local.permit.opener_entered = True
    block(
        "extra_final_http_header",
        lambda: budget._checked_request(
            never, connection, "POST", transport.PATH, raw, headers | {"X-external": "test"}
        ),
        "REVIEWED_HTTP_HEADERS_NOT_ADMITTED",
    )
    block(
        "changed_bytes_at_http_boundary",
        lambda: budget._checked_request(
            never, connection, "POST", transport.PATH, raw + b" ", headers
        ),
        "REVIEWED_BODY_NOT_ADMITTED",
    )
    budget._local.permit = None

    planner = snapshot_planner(legacy, test_token)
    dummy = {"choices": []}

    def connect(connection):
        connection.sock = fixture.OfflineSocket(dummy, seen)

    with patch.object(http.client.HTTPSConnection, "connect", connect), budget.installed():
        for simulated in raws:
            assert planner._post(transport.PATH, json.loads(simulated)) == dummy
        fixture.refuse(
            lambda: planner._post(transport.PATH, json.loads(raw)),
            denied,
            "REQUEST_BUDGET_EXHAUSTED",
        )
    assert len(seen) == len(raws) == 4 and all(
        row == f"POST {transport.PATH} HTTP/1.1" for row in seen
    )
    report = budget.report()
    assert report["http_request_entries"] == 4 and report["max_in_flight"] == 1
    assert [row["request_sha256"] for row in report["permits"]] == [
        row["sha256"] for row in reviewed
    ]
    legacy.write(
        output,
        {
            "actual_cloud_requests": 0,
            "synthetic_posts": 4,
            "additional_negative_controls": checks,
            "legacy_budget_controls_sha256": legacy.digest(product.RUN / "verification.json"),
            "launcher_sha256": legacy.digest(Path(__file__)),
        },
    )


def paid(legacy, summary, controls_record, review_sha):
    assert (
        Path.cwd() == product.NEXT and not product.CLAIM.exists() and not product.NOMINAL.exists()
    )
    assert summary["actual_cloud_requests"] == controls_record["actual_cloud_requests"] == 0
    assert controls_record["launcher_sha256"] == legacy.digest(Path(__file__))
    review = EGRESS / "review.json"
    assert review_sha == legacy.digest(review)
    assert legacy.read(review) == summary | {
        "controls_sha256": legacy.digest(EGRESS / "controls.json")
    }
    envelope = product.qualified(legacy)
    budget = guarded_budget(legacy, summary["requests"], summary["system_text"])

    def preflight():
        service, profile_id, metadata = product.production_profile(legacy, envelope)
        return (
            service,
            profile_id,
            metadata
            | {
                "egress_review_sha256": review_sha,
                "egress_launcher_sha256": legacy.digest(Path(__file__)),
            },
        )

    with patch.multiple(
        legacy,
        TREE=product.NEXT,
        CONFIG=CONFIG,
        OUTPUT=product.NOMINAL,
        OFFLINE=product.RUN,
        CLAIM=product.CLAIM,
        preflight=preflight,
        NominalBudget=budget,
    ):
        return legacy.run()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("preview", "controls", "paid"))
    parser.add_argument("--label", choices=("preview-a", "preview-b"))
    parser.add_argument("--review-sha")
    args = parser.parse_args()
    os.umask(0o077)
    assert Path.cwd() == product.NEXT
    if args.stage != "paid":
        sys.addaudithook(product.deny_network)
        assert set(os.environ) <= {
            "LC_ALL",
            "PATH",
            "MUJOCO_GL",
            "MUJOCO_EGL_DEVICE_ID",
            "LIBGL_ALWAYS_SOFTWARE",
        }
    legacy = product.bind(product.NEXT)
    pins = legacy.read(HERE / "plan.json")["inputs_sha256"]
    for name, digest in pins.items():
        assert legacy.digest(product.ROOT / name) == digest, name
    product.qualified(legacy)
    system, schema = frozen_policy(legacy)
    if args.stage == "preview":
        return preview(legacy, system, schema, EGRESS / args.label)
    summary = verify_previews(legacy, system, schema)
    record = EGRESS / "controls.json"
    if args.stage == "controls":
        return controls(legacy, summary, record)
    return paid(legacy, summary, legacy.read(record), args.review_sha)


if __name__ == "__main__":
    raise SystemExit(main())
