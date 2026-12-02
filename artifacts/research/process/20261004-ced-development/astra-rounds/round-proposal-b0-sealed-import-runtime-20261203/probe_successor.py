"""Recover the offline experiment using the exact frozen transport constants."""

import ast
import os
import sys
from pathlib import Path

CURRENT = Path(__file__).resolve()
sys.path.insert(0, str(CURRENT.parent))
import probe_project_load as parent  # noqa: E402

RECOVERY_FILE = parent.HERE.parent / "round-proposal-b0-sealed-offline-endpoint-20261203/plan.json"
RECOVERY = parent.read(RECOVERY_FILE)
OUTPUT = parent.CACHE / "b0-sealed-import-runtime-02"


def assignments(source):
    fields = {"HOST", "BASE_URL", "PATH"}
    document = ast.parse(source)
    values = {}
    for node in document.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id in fields for target in node.targets
        ):
            if len(node.targets) != 1 or node.targets[0].id in values:
                raise ValueError("ambiguous frozen transport constant")
            values[node.targets[0].id] = node.value
    if values.keys() != fields:
        raise ValueError("missing frozen transport constant")
    return values


def frozen_address(source):
    defined = assignments(source)
    match defined:
        case {
            "HOST": ast.Constant(value="api.openai.com"),
            "PATH": ast.Constant(value=path),
            "BASE_URL": ast.JoinedStr(
                values=[
                    ast.Constant(value="https://"),
                    ast.FormattedValue(
                        value=ast.Name(id="HOST", ctx=ast.Load()), conversion=-1, format_spec=None
                    ),
                ]
            ),
        } if type(path) is str and path == "/v1/chat/completions":
            endpoint = "https://" + defined["HOST"].value
        case _:
            raise ValueError("unexpected frozen transport expression")
    if parent.sha(endpoint.encode()) != RECOVERY["endpoint_sha256"]:
        raise ValueError("offline endpoint digest differs")
    if parent.sha((endpoint + path).encode()) != RECOVERY["url_sha256"]:
        raise ValueError("offline transport path digest differs")
    return endpoint


def verified_transport():
    source = parent.ORIGINAL_TRANSPORT.read_bytes()
    pin = RECOVERY["input_sha256"][parent.ORIGINAL_TRANSPORT.relative_to(parent.ROOT).as_posix()]
    if parent.sha(source) != pin:
        raise ValueError("frozen transport file digest differs")
    return source


def offline_endpoint():
    return frozen_address(verified_transport())


def endpoint_controls():
    source = verified_transport()
    accepted = offline_endpoint()
    assert parent.sha(accepted.encode()) == RECOVERY["endpoint_sha256"]
    for name, fragment in (
        ("duplicate_assignment", b'\nHOST = "api.openai.com"\n'),
        ("multiple_targets", b'\nHOST = ALIAS = "api.openai.com"\n'),
        ("format_conversion", source.replace(b"{HOST}", b"{HOST!r}")),
        ("extra_expression", source.replace(b"{HOST}", b"{HOST + '.invalid'}")),
        ("changed_request_path", source.replace(b"/v1/chat/completions", b"/unexpected")),
    ):
        value = (
            source + fragment if name in ("duplicate_assignment", "multiple_targets") else fragment
        )
        assert value != source
        parent.refused(lambda value=value: frozen_address(value), ValueError)


def main():
    os.umask(0o077)
    sys.addaudithook(parent.reject_network)
    for name, expected in RECOVERY["input_sha256"].items():
        assert parent.sha((parent.ROOT / name).read_bytes()) == expected, name
    if sys.argv[1:2] == ["run"]:
        endpoint_controls()
    parent.OUTPUT = OUTPUT
    parent.offline_endpoint = offline_endpoint
    parent.__file__ = str(CURRENT)
    parent.main()


if __name__ == "__main__":
    main()
