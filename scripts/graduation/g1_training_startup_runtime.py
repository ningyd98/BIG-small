"""Pure training startup preparation, loaded in the isolated generation with -I -S."""
import ast
import hashlib
import importlib.util
import inspect
import json
import os
import sys
import textwrap
from pathlib import Path
from types import SimpleNamespace


def extend_runtime(tree):
    site=Path(sys.executable).absolute().parent.parent/"lib/python3.12/site-packages"
    sys.path[:0]=[str(tree),str(tree/"src"),str(tree/"training/site"),str(site)]
    os.environ["MUJOCO_GL"]="disable"


def load_adapter(name,path,expected):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
        raise ValueError("startup adapter source mismatch")
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def shape_matches(frozen_builder, parameters):
    original=ast.parse(textwrap.dedent(inspect.getsource(frozen_builder)))
    original_step,=[n for n in ast.walk(original) if isinstance(n,ast.Assign)
                    and isinstance(n.targets[0],ast.Name) and n.targets[0].id=="contract"]
    new=ast.parse(textwrap.dedent(inspect.getsource(parameters)))
    new_return,=[n for n in ast.walk(new) if isinstance(n,ast.Return)]
    def fields(node):
        return {k.arg:ast.dump(k.value) for k in node.keywords
                if k.arg not in ("task_id","issued_at","valid_until","timestamp")}
    if fields(original_step.value)!=fields(new_return.value):
        raise ValueError("task constructor differs from frozen native V2")


def resolve_runtime_startup(protocol,tree):
    """Resolve fixed identities and backend class for future authorized runtime, without constructing it."""
    from scripts.graduation.g1_dual_trials import RegisteredAssemblyBackend
    from scripts.graduation.g1_dual_asset import ASSET_SHA
    from scripts.graduation.perception_io import sha
    backend=protocol["backend"]
    path=Path(inspect.getfile(RegisteredAssemblyBackend)).resolve()
    if (path!=tree/backend["source"] or sha(path)!=backend["source_sha256"] or
            backend["class"]!=RegisteredAssemblyBackend.__qualname__ or backend["view"]!="nominal"
            or backend["asset_sha256"]!=ASSET_SHA or protocol["runtime_build_sha256"]!=sha(tree/"runtime-build.json")):
        raise ValueError("startup backend or generation differs")
    return RegisteredAssemblyBackend


def main():
    tree=Path.cwd().resolve()
    if not (sys.flags.isolated and sys.flags.no_site):raise ValueError("isolated preparation required")
    extend_runtime(tree)
    from pydantic_core import to_jsonable_python
    from cloud_edge_robot_arm.research import native_collection_grounding as grounding
    from scripts.graduation import g1_dual_trials
    from scripts.graduation.perception_io import sha
    req=json.load(sys.stdin)
    path=Path(req["allocation_path"])
    blob=path.read_bytes()
    if hashlib.sha256(blob).hexdigest()!=req["allocation_sha256"]:raise ValueError("child source differs")
    doc=json.loads(blob);case=doc["case"]
    handoff=SimpleNamespace(allocation_path=path,allocation_bytes=blob,runtime_root=tree)
    adapter=load_adapter("borrowed_owner",Path(req["owner_module"]),req["owner_sha"])
    shared=load_adapter("startup_contract_fields",Path(req["fields_module"]),req["fields_sha"])
    ctx=adapter.resolve_task_context(handoff,issuer_template=Path(req["template"]),
                                     placement_registration=Path(req["placement_source"]))
    shape_matches(grounding.build_collection_contract_v2,shared.collection_task_parameters_v2)
    fields=shared.collection_task_parameters_v2(grounding.action_horizons(use_v2=True),use_physics_timeout=True)
    impl=Path(inspect.getfile(g1_dual_trials.RegisteredAssemblyBackend)).resolve()
    backend=dict(source=str(impl.relative_to(tree)),source_sha256=sha(impl),
                 asset_sha256=doc["asset_sha256"],view=case["view"],**{"class":"RegisteredAssemblyBackend"})
    fixed=dict(run_id=case["run_id"],task_id=ctx["task_id"],plan_id=ctx["plan_id"],scene_id=case["scene_id"],
               seed=case["visual_seed"],reset_fixture_center_m=case["reset_fixture_center_m"],yaw_rad=case["yaw_rad"],
               physical_object_mass_kg=case["physical_object_mass_kg"])
    spec=dict(fixed=fixed,backend=backend,role=ctx["intent_descriptor"],role_sha256=ctx["role_digest"],
              proposal_sha256=ctx["issued_case_digest"],contract_fields=to_jsonable_python(fields),
              action_scope=ctx["bounded_skill"],runtime_build_sha256=doc["runtime_build_sha256"])
    resolve_runtime_startup(spec,tree)
    if "issued_protocol" in req:
        issued=json.loads(Path(req["issued_protocol"]).read_bytes())
        if any(issued[k]!=v for k,v in spec.items()):raise ValueError("persisted startup semantics differ")
        resolved=resolve_runtime_startup(issued,tree)
        if resolved is not g1_dual_trials.RegisteredAssemblyBackend:raise ValueError("wrong backend provider")
    print(json.dumps(spec,sort_keys=True))


if __name__=="__main__":
    main()
