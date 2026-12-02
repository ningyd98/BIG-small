"""Load registered project Python source from one Linux-sealed archive."""

import fcntl
import hashlib
import importlib.abc
import importlib.machinery
import io
import os
import sys
import time
import zipfile
from pathlib import Path, PurePosixPath

REQUIRED_SEALS = fcntl.F_SEAL_WRITE | fcntl.F_SEAL_GROW | fcntl.F_SEAL_SHRINK | fcntl.F_SEAL_SEAL
NAMESPACES = {"cloud_edge_robot_arm", "scripts"}
MAX_ARCHIVE_BYTES = 8 * 1024 * 1024


def sha(data):
    return hashlib.sha256(data).hexdigest()


def is_project_name(name):
    return name.split(".", 1)[0] in NAMESPACES


def source_member(name):
    path = PurePosixPath(name)
    valid_project_path = name.startswith(("src/cloud_edge_robot_arm/", "scripts/"))
    if (
        not valid_project_path
        or path.as_posix() != name
        or ".." in path.parts
        or path.suffix != ".py"
    ):
        raise ValueError(f"invalid project member {name!r}")
    return path


def build_zip(root, expected):
    destination = io.BytesIO()
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, digest in sorted(expected.items()):
            path = root / source_member(name)
            if any(part.is_symlink() for part in (path, *path.parents)) or not path.is_file():
                raise ValueError(f"project source is unavailable {name}")
            data = path.read_bytes()
            if sha(data) != digest:
                raise ValueError(f"project source changed while packaging {name}")
            member = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100444 << 16
            archive.writestr(member, data)
    return destination.getvalue()


def sealed_descriptor(data, *, seal=True):
    descriptor = os.memfd_create("b0-project-python", os.MFD_ALLOW_SEALING | os.MFD_CLOEXEC)
    try:
        written = os.write(descriptor, data)
        if written != len(data):
            raise OSError("short write for project source archive")
        if seal:
            fcntl.fcntl(descriptor, fcntl.F_ADD_SEALS, REQUIRED_SEALS)
    except BaseException:
        os.close(descriptor)
        raise
    return descriptor


class SealedProject:
    def __init__(self, fd, expected, archive_sha):
        size = os.fstat(fd).st_size
        if fcntl.fcntl(fd, fcntl.F_GET_SEALS) != REQUIRED_SEALS:
            raise ValueError("incomplete archive seal")
        if not 0 < size <= MAX_ARCHIVE_BYTES:
            raise ValueError("unexpected sealed archive size")
        raw = os.pread(fd, size, 0)
        if len(raw) != size or sha(raw) != archive_sha:
            raise ValueError("sealed archive generation mismatch")
        self.archive = zipfile.ZipFile(io.BytesIO(raw), "r")
        self.expected = expected
        self.archive_sha = archive_sha
        self.size = size
        names = self.archive.namelist()
        if names != sorted(expected):
            raise ValueError("sealed archive members differ from the source manifest")
        self.modules = {}
        self.packages = set()
        self.nonimportable = []
        for name in names:
            path = source_member(name)
            parts = path.parts[1:] if path.parts[0] == "src" else path.parts
            package = parts[-1] == "__init__.py"
            module_parts = parts[:-1] if package else (*parts[:-1], path.stem)
            if not all(part.isidentifier() for part in module_parts):
                self.nonimportable.append(name)
                continue
            fullname = ".".join(module_parts)
            if fullname in self.modules:
                raise ValueError(f"duplicate project module {fullname}")
            self.modules[fullname] = name, package
            self.packages.update(".".join(parts[:length]) for length in range(1, len(parts)))

    def read(self, name):
        body = self.archive.read(name)
        if sha(body) != self.expected[name]:
            raise ValueError(f"sealed source hash mismatch {name}")
        return body


class ProjectFinder(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def __init__(self, project, root, *, logical_file):
        self.project = project
        self.root = root
        self.logical_file = logical_file
        self.history = []
        self.compiling = {}
        self.executing = set()
        self.audit_compile = []
        self.audit_exec = []
        self.external_code = set()
        self.refusals = []

    def install(self):
        loaded = sorted(name for name in sys.modules if is_project_name(name))
        if loaded:
            raise ValueError(f"preloaded project modules {loaded}")
        sys.addaudithook(self.audit)
        sys.meta_path.insert(0, self)

    def find_spec(self, fullname, _path=None, _target=None):
        if not is_project_name(fullname):
            return None
        member = self.project.modules.get(fullname)
        if member is None:
            if fullname in self.project.packages:
                spec = importlib.machinery.ModuleSpec(fullname, loader=None, is_package=True)
                spec.submodule_search_locations[:] = [
                    f"sealed://{self.project.archive_sha}/{fullname}"
                ]
                return spec
            raise ModuleNotFoundError(
                f"project import outside the sealed inventory {fullname}", name=fullname
            )
        name, package = member
        origin = f"sealed://{self.project.archive_sha}/{name}"
        spec = importlib.machinery.ModuleSpec(fullname, self, origin=origin, is_package=package)
        if package:
            spec.submodule_search_locations[:] = [origin.rsplit("/", 1)[0]]
        return spec

    def create_module(self, _spec):
        return None

    def exec_module(self, module):
        started = time.monotonic_ns()
        name = module.__name__
        member, _package = self.project.modules[name]
        origin = module.__spec__.origin
        data = self.project.read(member)
        digest = self.project.expected[member]
        self.compiling[origin] = digest
        try:
            code = compile(data, origin, "exec", dont_inherit=True)
        finally:
            del self.compiling[origin]
        if code.co_filename != origin:
            raise ValueError("unexpected source code filename")
        module.__file__ = str(self.root / member) if self.logical_file else origin
        self.executing.add(id(code))
        try:
            exec(code, vars(module))
        finally:
            self.executing.remove(id(code))
        self.history.append(
            {
                "module": name,
                "member": member,
                "source_sha256": digest,
                "origin": origin,
                "file": module.__file__,
                "read_and_execute_wall_ns": time.monotonic_ns() - started,
            }
        )

    def audit(self, event, args):
        if event == "compile":
            raw, origin = args
            if isinstance(origin, str) and origin.startswith("sealed://"):
                if not isinstance(raw, bytes) or self.compiling.get(origin) != sha(raw):
                    raise ValueError("compile source outside the sealed loader")
                self.audit_compile.append(origin)
        elif event == "exec":
            code = args[0]
            origin = code.co_filename
            if origin.startswith("sealed://"):
                if id(code) not in self.executing:
                    raise ValueError("execute source outside the sealed loader")
                self.audit_exec.append(origin)
        else:
            return
        if origin.startswith("/"):
            path = Path(origin)
            if path.is_relative_to(self.root):
                relative = path.relative_to(self.root).as_posix()
                if relative.startswith(("src/cloud_edge_robot_arm/", "scripts/")):
                    self.refusals.append((event, relative))
                    raise ValueError(f"project {event} from mutable disk {relative}")
            self.external_code.add(origin)
