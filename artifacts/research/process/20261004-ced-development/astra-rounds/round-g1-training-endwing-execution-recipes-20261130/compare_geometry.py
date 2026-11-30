exec(open(__file__.replace("compare_geometry.py","read.py")).read().split('for slot in')[0])
from scripts.graduation import g1_dual_asset as asset
from scripts.graduation.g1_training_execution_contract import request_for_slot
def diff(a,b,key):
    if isinstance(a,dict) and isinstance(b,dict):
        for k in sorted(set(a)|set(b)):diff(a.get(k),b.get(k),key+"/"+k)
    elif a!=b:print(key,a,b)
for slot in ("fit-a","fit-b"):
    task,p,c,base=request_for_slot(tree,build["derivation"],batch,slot)
    print(slot);diff(base["geometry"],asset.geometry_descriptor(),"")
