"""Cold check from pip's selected local URLs and wheel member bytes."""
import copy
import hashlib
import json
import re
import zipfile
from pathlib import Path
from urllib.parse import unquote,urlsplit

here=Path(__file__).resolve().parent
read=lambda p:json.loads(p.read_bytes())
sha=lambda b:hashlib.sha256(b).hexdigest()
plan=read(here/"plan.json")
root=next(Path(k).parent for k in plan["inputs_sha256"] if k.endswith("/install.json"))
public=read(here/"release-notices.json")
archive_sets={}
for group,report in [("runtime","install.json"),("build","build-tools.json")]:
    selected={}
    for row in read(root/report)["install"]:
        path=Path(unquote(urlsplit(row["download_info"]["url"]).path))
        with zipfile.ZipFile(path) as z:
            files={}
            for k in z.namelist():
                if k.endswith("/"):
                    continue
                parts=k.lower().split("/")
                if (any(v.endswith(".dist-info") and parts[i+1] in {"licenses","licences","sboms"} for i,v in enumerate(parts[:-1]))
                    or re.match(r"^(license|licence|notice|copying|copyright|authors|attribution|third.party)(?:s?($|[- _.]))",parts[-1])
                    or any(re.fullmatch(r"(?:third[-_ ]?party[-_ ]?(?:licenses?|notices?)|notices)",p) for p in parts[:-1])):
                    files[k]=sha(z.read(k))
            name=row["metadata"]["name"]
            selected[name]=(row["metadata"]["version"],sha(path.read_bytes()),files)
    archive_sets[group]=selected


def verify(catalog):
    for group,expected in archive_sets.items():
        rows=catalog[group]
        if len(rows)!=len(expected) or {x["name"] for x in rows}!=set(expected):
            raise ValueError("package group differs")
        for x in rows:
            ver,digest,files=expected[x["name"]]
            if (x["version"],x["sha256"])!=(ver,digest):
                raise ValueError("wheel identity differs")
            if {n["path"]:n["sha256"] for n in x["notices"]}!=files or len(x["notices"])!=len(files):
                raise ValueError("notice membership or bytes differ")
    project=next(x for x in catalog["runtime"] if x["role"]=="project")
    assert all(not project[k] for k in ["license","license_expression","license_files","license_classifiers","notices"])


verify(public)
for case in ["same_name_old_wheel","notice_byte","missing_nested_notice","build_as_runtime"]:
    altered=copy.deepcopy(public)
    if case=="same_name_old_wheel":
        project=next(x for x in altered["runtime"] if x["role"]=="project")
        original=here.parent/"round-harness-current-offline-install-20261130/plan.json"
        project["sha256"]=sha((Path(read(original)["wheelhouse"])/project["wheel"]).read_bytes())
    elif case=="notice_byte":
        row=next(x for x in altered["runtime"] if x["notices"])
        n=row["notices"][0]
        data=next(p for p in plan["source_wheels"]["runtime"] if p["name"]==row["name"])
        house=Path(read(here.parent/"round-harness-current-offline-install-20261130/plan.json")["wheelhouse"])
        with zipfile.ZipFile(house/data["filename"]) as z:
            n["sha256"]=sha(z.read(n["path"])+b" ")
    elif case=="missing_nested_notice":
        ns=next(x["notices"] for x in altered["build"] if x["name"]=="setuptools")
        ns.remove(next(n for n in ns if "/_vendor/" in n["path"]))
    else:
        altered["runtime"].append(altered["build"].pop())
    try:
        verify(altered)
    except ValueError as error:
        print(case,str(error))
    else:
        raise AssertionError(case)
print("verified",len(public["runtime"]),len(public["build"]),sha((here/"release-notices.json").read_bytes()))
