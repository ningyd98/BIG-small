"""Read only the pinned local distribution archives and their two installation reports."""
import base64
import csv
import hashlib
import io
import json
import re
import tomllib
import zipfile
from collections import Counter
from email.parser import BytesParser
from email.policy import compat32
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

HERE = Path(__file__).resolve().parent
PLAN = json.loads((HERE / "plan.json").read_bytes())
NAME = re.compile(r"^(?:licen[cs]es?|copying|copyright|notice|authors|attributions?|third[-_. ]?party)(?:$|[-_. ])", re.I)
canonical = lambda s: re.sub("[-_.]+", "-", s).lower()
sha = lambda b: hashlib.sha256(b).hexdigest()
read = lambda p: json.loads(p.read_bytes())


def table(data):
    rows = list(csv.reader(io.StringIO(data.decode("utf-8"))))
    records = {k:(h,n) for k,h,n in rows}
    if len(records) != len(rows):
        raise ValueError("duplicate RECORD member")
    return records


def check_entry(data, entry):
    h, length = entry
    algorithm, encoded = h.split("=", 1)
    if algorithm not in {"sha256","sha384","sha512"}:
        raise ValueError("unexpected digest algorithm")
    actual = base64.urlsafe_b64encode(hashlib.new(algorithm,data).digest()).rstrip(b"=").decode()
    if actual != encoded or len(data) != int(length):
        raise ValueError("RECORD hash or length mismatch")


def notice_kind(key):
    path = PurePosixPath(key)
    parts = [s.lower() for s in path.parts]
    if "sboms" in parts:
        return "bundled_component_inventory"
    if any(part.endswith(".dist-info") and i+1<len(parts) and parts[i+1] in {"licenses","licences"}
           for i,part in enumerate(parts)) or NAME.match(path.name):
        return "notice"
    if any(re.fullmatch(r"(?:third[-_ ]?party[-_ ]?(?:licenses?|notices?)|notices)",part) for part in parts[:-1]):
        return "notice"
    return None


def inventory(stage, report, site, pins, previous, direct, house, dist):
    result=[]
    for row in report["install"]:
        name=row["metadata"]["name"]
        pin=pins[name]
        url=urlsplit(row["download_info"]["url"])
        path=Path(unquote(url.path))
        assert url.scheme=="file" and not url.netloc and path.resolve()==(
            (dist if canonical(name)=="big-small" else house)/pin["filename"]).resolve()
        digest=sha(path.read_bytes())
        assert digest==pin["sha256"]==row["download_info"]["archive_info"]["hashes"]["sha256"]==previous[name]["sha256"]
        with zipfile.ZipFile(path) as wheel:
            members=[k for k in wheel.namelist() if not k.endswith("/")]
            assert len(members)==len(set(members)) and all(not PurePosixPath(k).is_absolute() and ".." not in PurePosixPath(k).parts for k in members)
            meta,=[k for k in members if k.count("/")==1 and k.endswith(".dist-info/METADATA")]
            info=meta.split("/")[0]
            m=BytesParser(policy=compat32).parsebytes(wheel.read(meta))
            assert canonical(m["Name"])==canonical(name) and m["Version"]==pin["version"]==previous[name]["version"]
            assert wheel.read(meta)==(site/meta).read_bytes()
            record=info+"/RECORD"
            wr=table(wheel.read(record))
            assert set(members)==set(wr)
            for k,entry in wr.items():
                if k!=record:
                    check_entry(wheel.read(k),entry)
            assert wr[record]==("","")
            ir=table((site/record).read_bytes())
            unhashed=Counter()
            for k,entry in ir.items():
                target=(site/k).resolve()
                assert target.is_relative_to(site.parents[2]) and target.is_file()
                if entry[0]:
                    check_entry(target.read_bytes(),entry)
                else:
                    assert k==record or k.endswith(".pyc")
                    unhashed["generated_bytecode" if k.endswith(".pyc") else "RECORD"]+=1
            declarations=m.get_all("License-File",[])
            assert all(info+"/licenses/"+n in members for n in declarations)
            notices=[]
            for k in sorted(members):
                kind=notice_kind(k)
                if not kind:
                    continue
                assert k in ir and (site/k).read_bytes()==wheel.read(k)
                notices.append(dict(kind=kind,path=k,bytes=len(wheel.read(k)),sha256=sha(wheel.read(k)),installed_match=True))
            role="build tool" if stage=="build" else ("project" if canonical(name)=="big-small" else "direct" if canonical(name) in direct else "transitive")
            result.append(dict(name=name,version=m["Version"],role=role,wheel=path.name,bytes=path.stat().st_size,sha256=digest,
                license_expression=m.get("License-Expression"),license=m.get("License"),license_files=declarations,
                license_classifiers=[v for v in m.get_all("Classifier",[]) if v.startswith("License ::")],
                metadata_sha256=sha(wheel.read(meta)),wheel_record_sha256=sha(wheel.read(record)),
                installed_record_sha256=sha((site/record).read_bytes()),wheel_record_rows=len(wr),installed_record_rows=len(ir),
                unhashed_installed=dict(unhashed),installed_only_nonbytecode=sorted(k for k in ir if k not in wr and not k.endswith(".pyc")),
                archive_only=sorted(set(wr)-set(ir)),notices=notices))
    assert len(result)==len(pins)==len(previous)
    return sorted(result,key=lambda x:canonical(x["name"]))


def main():
    for k,v in PLAN["inputs_sha256"].items():
        assert sha(Path(k).read_bytes())==v
    original=HERE.parent/"round-harness-current-offline-install-20261130"
    old=read(original/"installation.public.json")
    house=Path(read(original/"plan.json")["wheelhouse"])
    reports={Path(k).name:Path(k) for k in PLAN["inputs_sha256"] if Path(k).is_absolute()}
    root=reports["install.json"].parent
    project=tomllib.loads(Path("pyproject.toml").read_text())["project"]
    direct={canonical(re.match(r"[a-zA-Z0-9._-]+",req)[0]) for req in project["dependencies"]}
    output={"wheel_source_revision":old["revision"],"active_extras":[],"declared_dependencies":project["dependencies"],
            "optional_groups":project["optional-dependencies"],"bootstrap":{}}
    for stage,env,report,prior in [("runtime","run","install.json","installed"),("build","build","build-tools.json","build_packages")]:
        site=root/env/"lib/python3.12/site-packages"
        rows=inventory(stage,read(reports[report]),site,{v["name"]:v for v in PLAN["source_wheels"][stage]},
                       {v["name"]:v for v in old[prior]},direct,house,root/"dist")
        output[stage]=rows
        names={canonical(row["name"]) for row in rows}
        boot=[]
        for meta in site.glob("*.dist-info/METADATA"):
            m=BytesParser().parsebytes(meta.read_bytes())
            if canonical(m["Name"]) not in names:
                boot.append(dict(name=m["Name"],version=m["Version"],metadata_sha256=sha(meta.read_bytes())))
        output["bootstrap"][stage]=boot
    return output


if __name__=="__main__":
    print(json.dumps(main(),indent=2,sort_keys=True))
