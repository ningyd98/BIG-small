"""Two interval-union calculations plus conservative bounds for unsynchronized totals."""
from collections import Counter
import json

from read_consumers import HERE, RAW, digest, read


def merged(intervals):
    total=0
    right=-1
    for start,end in sorted(intervals):
        assert end>=start
        total+=max(0,end-max(start,right))
        right=max(right,end)
    return total


def sweep(intervals):
    events=Counter()
    for a,b in intervals:
        events[a]+=1
        events[b]-=1
    level=total=previous=0
    for ns,change in sorted(events.items()):
        if level:
            total+=ns-previous
        previous=ns
        level+=change
        assert level>=0
    assert not level
    return total


def duration(spans):
    pairs=[(s["start_ns"],s["end_ns"]) for s in spans]
    n=merged(pairs)
    assert n==sweep(pairs)
    return n


def audit():
    clock=read(RAW/"clock.json")
    all_spans=read(RAW/"native-timing.json")["spans"]
    by_seq={s["seq"]:s for s in all_spans}
    children={}
    exclusive=Counter()
    for s in all_spans:
        if s["parent"] is not None:
            parent=by_seq[s["parent"]]
            assert parent["start_ns"]<=s["start_ns"]<=s["end_ns"]<=parent["end_ns"]
        children.setdefault(s["parent"],[]).append(s)
    for s in all_spans:
        exclusive[s["label"]]+=s["end_ns"]-s["start_ns"]-duration(children.get(s["seq"],[]))
    controller,=children[None]
    assert sum(exclusive.values())==duration([controller])
    capture=[s for s in all_spans if s["label"]=="backend_capture"]
    render=[s for s in all_spans if s["label"].startswith("render_")]
    for s in render:
        a=by_seq[s["parent"]]
        while a["label"]!="backend_capture":
            a=by_seq[a["parent"]]
    cache_upper=duration(capture)-duration(render)
    cost=clock["active_cost"]
    post=[(a,b) for phase,label,a,b in clock["boundary_spans"] if phase=="post" and label=="apply_supervision"]
    assert merged(post)==sweep(post) and min(a for a,b in post)>=controller["end_ns"]
    apply=merged(post)
    gap=clock["step_window"]["end_ns"]-clock["step_window"]["start_ns"]-5_000_000_000
    assert gap==3_336_612_044
    ticks=read(RAW/"monitor-profile.json")["ticks"]
    assert [i for i,_,_ in ticks]==list(range(158,938))
    # The role validator ends with one mandatory pin call on every normal return.
    # Check historical source and keep a second bound which assumes no nesting.
    role="src/cloud_edge_robot_arm/vision/worker_runtime.py"
    old=read(HERE.parent/"round-b0-native-root-descriptor-timing-20261129/plan.json")
    from pathlib import Path
    assert digest(Path(role))==old["source_sha256"][role]
    role_n,role_ns=cost["runtime.role_sources"]
    inv_n,inv_ns=cost["runtime.full_inventory"]
    assert role_n==inv_n==794
    shared=sum(cost[k][1] for k in ["repository.bootstrap","runtime.observer","runtime.optional_sources"])
    components={"all_foreground_capture_except_native_render":cache_upper,
                "whole_post_supervision":apply,"session_encode_even_if_overlapping":duration([s for s in all_spans if s["label"]=="session_encode"]),
                "entire_bootstrap_observer_optional_source_calls":shared}
    base=sum(components.values())
    return {"step_ns":gap+5_000_000_000,"gap_ns":gap,"exclusive_controller_costs_ns":exclusive,
            "measured_monitor_tick_sum_ns":sum(t[2] for t in ticks),"inclusive_active_cost":cost,
            "capture_ns":duration(capture),"native_render_union_ns":duration(render),"upper_components_ns":components,
            "pure_source_plus_capture_and_post_upper_without_role_ns":base,
            "with_all_role_work_upper_ns":base+role_ns,
            "if_all_794_role_checks_nested_original_inventory_upper_ns":base+role_ns-inv_ns,
            "without_role_still_missing_ns":gap-base,
            "scope":"Only named reusable source work, foreground capture work and post supervision. No dynamic lease, collision or deadline check removed.",
            "measured_end_to_end_savings_lower_ns":0,"background_encode_credit_ns":0,
            "independent_interval_algorithms":["sorted union","endpoint sweep"],
            "driver_sha256":digest(Path(__file__))}


if __name__=="__main__":
    print(json.dumps(audit(),indent=2))
