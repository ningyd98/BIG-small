from sources import *
task,p,c,base=request_for_slot(tree,build["derivation"],batch,"fit-a")
ordinary=nc._registered_collection_protocol_v2()
print("base keys",sorted(ordinary));print("settings",ordinary["settings"])
print("family",asset.FAMILY,"asset",asset.ASSET_PATH)
for label,call in {
    "family":lambda:nc.marker_family(asset.FAMILY).family_id,
    "sources":lambda:len(nc.source_inventory(marker_family_id=asset.FAMILY,protocol_schema=nc.TRAINING_MEASUREMENT_SCHEMA)),
    "geometry":lambda:NativeGeometryRegistration(base["geometry"]).marker_family_id,
    "required paths":lambda:required_native_source_paths(marker_family_id=asset.FAMILY),
    "recovery reference":lambda:sorted(grounding.release_reference_registration(nc.source_inventory(),base["geometry"])),
}.items():
    try:print(label,call())
    except Exception as exc:print(label,type(exc).__name__,str(exc))
print("source_generation",p.keys())
