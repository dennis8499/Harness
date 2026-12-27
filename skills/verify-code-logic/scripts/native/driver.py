"""Disposable Python driver. Never import this module on the coordinator."""

import contextlib
import asyncio
import builtins
import dataclasses
import datetime
import enum
import functools
import importlib
import inspect
import json
import os
import runpy
import signal
import shutil
import sys
import tempfile
from types import SimpleNamespace
from pathlib import Path

sys.path[:0] = [".", "src"]
if Path("tests").is_dir():
    sys.path.append("tests")
CASE_SECONDS = 0


class CaseTimeout(BaseException):
    pass


def timed_out(*args):
    raise CaseTimeout()


if CASE_SECONDS:
    signal.signal(signal.SIGALRM, timed_out)


def compact(value):
    try:
        text = json.dumps(value, allow_nan=False, default=encode_value)
        if len(text) <= 4096:
            return {"value": json.loads(text)}
    except (ValueError, TypeError, OverflowError, RecursionError):
        pass
    return {}


def encode_value(value):
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {field.name: getattr(value, field.name) for field in dataclasses.fields(value)}
    if isinstance(value, enum.Enum):
        return value.value
    if isinstance(value, (datetime.datetime, datetime.date, datetime.time)):
        return value.isoformat()
    if isinstance(value, bytes):
        encoded = {"bytes_hex": value.hex()}
        try:
            encoded["bytes_text"] = value.decode("utf-8")
        except UnicodeDecodeError:
            pass
        return encoded
    if isinstance(value, Path):
        for name, root in getattr(VLogic, "fixture_roots", {}).items():
            try:
                relative = value.resolve(strict=False).relative_to(root.resolve(strict=False))
            except ValueError:
                continue
            return {"fixture": name, "path": relative.as_posix()}
        return str(value)
    raise TypeError(type(value).__name__)


class VLogic:
    events = []
    frames = {}
    calls = []
    fixture_roots = {}

    @classmethod
    def enter(cls, key, values):
        at = len(cls.events)
        cls.hit(">" + key)
        row = dict(id=key, start=at)
        if at and len(cls.calls) < 256:
            row["inputs"] = compact(values)
        cls.frames[id(sys._getframe(1))] = row

    @classmethod
    def returned(cls, value):
        current = cls.frames.get(id(sys._getframe(1)))
        if current and "inputs" in current:
            current["output"] = compact(value)
        return value

    @classmethod
    def failed(cls):
        current = cls.frames.get(id(sys._getframe(1)))
        if current:
            current["exception"] = type(sys.exc_info()[1]).__name__

    @classmethod
    def leave(cls, key):
        current = cls.frames.pop(id(sys._getframe(1)), None)
        cls.hit("<" + key)
        if current and current["start"] and len(cls.calls) < 256:
            if (
                "output" not in current
                and "exception" not in current
                and "inputs" in current
                and not sys._getframe(1).f_code.co_flags
                & (inspect.CO_GENERATOR | inspect.CO_ASYNC_GENERATOR)
            ):
                current["output"] = {"value": None}
            current["end"] = len(cls.events)
            cls.calls.append(current)

    @classmethod
    def wrap(cls, key, fn):
        @functools.wraps(fn)
        def call(*args, **kwargs):
            cls.enter(key, list(args) if not kwargs else None)
            try:
                return cls.returned(fn(*args, **kwargs))
            except BaseException:
                cls.failed()
                raise
            finally:
                cls.leave(key)

        return call

    @classmethod
    def suspend(cls, key, item):
        cls.hit("~" + key)
        try:
            return (yield item)
        finally:
            cls.hit("^" + key)

    @classmethod
    def hit(cls, key):
        if len(cls.events) >= 8192:
            raise RuntimeError("trace limit")
        cls.events.append(key)

    @classmethod
    def test(cls, key, value):
        cls.hit(key + (".1" if value else ".0"))
        return value

    @classmethod
    def items(cls, key, values):
        for item in values:
            cls.hit(key + ".1")
            yield item
        cls.hit(key + ".0")

    @classmethod
    def arm(cls, key, number):
        for i in range(len(cls.events) - 1, -1, -1):
            if cls.events[i] == key + ".0":
                del cls.events[i]
                break
        cls.hit(key + "." + str(number))


class Fake:
    def __init__(self, methods, counts):
        self.methods = methods
        self.counts = counts
        self.positions = {}

    def __getattr__(self, name):
        if name not in self.methods:
            raise AttributeError(name)

        def invoke(*a, **kw):
            self.counts[name] = self.counts.get(name, 0) + 1
            item = self.methods[name]
            if isinstance(item, dict) and set(item) == {"responses"}:
                position = self.positions.get(name, 0)
                self.positions[name] = position + 1
                return item["responses"][position]
            return item

        return invoke


class ConstantCallable:
    def __init__(self, value):
        self.value = value

    def __call__(self, *args, **kwargs):
        return self.value


def fixture_type(name, namespace):
    if name in namespace and isinstance(namespace[name], type):
        return namespace[name]
    module_name, dot, type_name = name.rpartition(".")
    if not dot:
        raise TypeError("fixture type not found: " + name)
    value = importlib.import_module(module_name)
    for part in type_name.split("."):
        value = getattr(value, part)
    if not isinstance(value, type):
        raise TypeError("fixture type is not a class: " + name)
    return value


def tree_parts(relative):
    if not isinstance(relative, str) or not relative:
        raise TypeError("synthetic tree paths must be non-empty strings")
    normalized = relative.replace("\\", "/")
    parts = normalized.split("/")
    if (
        normalized.startswith("/")
        or (len(normalized) >= 2 and normalized[1] == ":")
        or any(part in {"", ".", ".."} or ":" in part or part.endswith((" ", ".")) for part in parts)
    ):
        raise ValueError("synthetic tree paths must stay inside the temporary directory")
    return parts


def fixture(value, counts, folder, namespace):
    if isinstance(value, dict) and set(value) == {"stub"}:
        return Fake(
            {name: fixture(result, counts, folder, namespace) for name, result in value["stub"].items()},
            counts,
        )
    if isinstance(value, dict) and set(value) == {"object"}:
        return SimpleNamespace(
            **{
                name: fixture(result, counts, folder, namespace)
                for name, result in value["object"].items()
            }
        )
    if isinstance(value, dict) and set(value) == {"call"}:
        return ConstantCallable(fixture(value["call"], counts, folder, namespace))
    if isinstance(value, dict) and set(value) == {"datetime"}:
        return datetime.datetime.fromisoformat(value["datetime"])
    if isinstance(value, dict) and set(value) == {"date"}:
        return datetime.date.fromisoformat(value["date"])
    if isinstance(value, dict) and set(value) == {"enum"}:
        spec = value["enum"]
        cls = fixture_type(spec["type"], namespace)
        if not issubclass(cls, enum.Enum):
            raise TypeError("fixture enum type is not an enum")
        return cls(spec["value"])
    if isinstance(value, dict) and set(value) == {"dataclass"}:
        spec = value["dataclass"]
        cls = fixture_type(spec["type"], namespace)
        if not dataclasses.is_dataclass(cls):
            raise TypeError("fixture type is not a dataclass")
        fields = {
            name: fixture(result, counts, folder, namespace)
            for name, result in spec["fields"].items()
        }
        return cls(**fields)
    if isinstance(value, dict) and set(value) == {"file"}:
        file = Path(folder) / ("synthetic" + str(len(list(Path(folder).iterdir()))) + ".txt")
        file.write_bytes(value["file"].encode("utf8"))
        return file
    if isinstance(value, dict) and set(value) == {"bytes_hex"}:
        return bytes.fromhex(value["bytes_hex"])
    if isinstance(value, dict) and set(value) == {"tree_path"}:
        spec = value["tree_path"]
        if not isinstance(spec, dict) or "relative" not in spec:
            raise TypeError("synthetic tree path requires a relative field")
        relative = spec["relative"]
        if not isinstance(relative, str):
            raise TypeError("synthetic tree path relative value must be text")
        tree_spec = {name: result for name, result in spec.items() if name != "relative"}
        base = fixture({"tree": tree_spec}, counts, folder, namespace)
        return base if relative == "" else base.joinpath(*tree_parts(relative))
    if isinstance(value, dict) and set(value) == {"tree"}:
        spec = value["tree"]
        if not isinstance(spec, dict):
            raise TypeError("synthetic tree must be a mapping")
        structured = bool(set(spec) & {"files", "symlinks", "id"})
        if structured:
            if not set(spec) <= {"files", "symlinks", "id"}:
                raise TypeError("synthetic tree has unknown fields")
            files = spec.get("files", {})
            links = spec.get("symlinks", {})
            tree_id = spec.get("id")
            if tree_id is not None and (not isinstance(tree_id, str) or not tree_id):
                raise TypeError("synthetic tree id must be a non-empty string")
        else:
            files, links, tree_id = spec, {}, None
        if not isinstance(files, dict) or not isinstance(links, dict):
            raise TypeError("synthetic tree files and symlinks must be mappings")
        base = Path(folder) / ("synthetic-tree" + str(len(list(Path(folder).iterdir()))))
        base.mkdir()
        for relative, content in files.items():
            parts = tree_parts(relative)
            destination = base.joinpath(*parts)
            destination.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(content, str):
                destination.write_bytes(content.encode("utf8"))
            elif isinstance(content, dict) and set(content) == {"bytes_hex"}:
                destination.write_bytes(bytes.fromhex(content["bytes_hex"]))
            else:
                raise TypeError("synthetic tree contents must be text or bytes_hex")
        for relative, target in links.items():
            parts = tree_parts(relative)
            if not isinstance(target, str) or not target:
                raise TypeError("synthetic symlink targets must be non-empty relative paths")
            normalized_target = target.replace("\\", "/")
            if normalized_target.startswith("/") or (
                len(normalized_target) >= 2 and normalized_target[1] == ":"
            ):
                raise ValueError("synthetic symlink targets must stay inside the temporary directory")
            link = base.joinpath(*parts)
            link.parent.mkdir(parents=True, exist_ok=True)
            target_path = (link.parent / normalized_target).resolve(strict=False)
            try:
                target_path.relative_to(base.resolve(strict=False))
            except ValueError as error:
                raise ValueError(
                    "synthetic symlink targets must stay inside the temporary directory"
                ) from error
            os.symlink(target, link, target_is_directory=target_path.is_dir())
        if tree_id is not None:
            if tree_id in VLogic.fixture_roots:
                raise ValueError("duplicate synthetic tree id")
            VLogic.fixture_roots[tree_id] = base
        return base
    if isinstance(value, dict) and set(value) == {"path"}:
        spec = value["path"]
        if not isinstance(spec, dict) or set(spec) != {"root", "relative"}:
            raise TypeError("synthetic path requires root and relative fields")
        root_id, relative = spec["root"], spec["relative"]
        if not isinstance(root_id, str) or root_id not in VLogic.fixture_roots:
            raise ValueError("synthetic path refers to an unknown tree id")
        base = VLogic.fixture_roots[root_id]
        if not isinstance(relative, str):
            raise TypeError("synthetic path relative value must be text")
        return base if relative == "" else base.joinpath(*tree_parts(relative))
    if isinstance(value, list):
        return [fixture(item, counts, folder, namespace) for item in value]
    if isinstance(value, dict):
        return {name: fixture(item, counts, folder, namespace) for name, item in value.items()}
    return value


def needs_temp(value):
    if isinstance(value, dict):
        return set(value) in ({"file"}, {"tree"}, {"path"}, {"tree_path"}) or any(
            needs_temp(item) for item in value.values()
        )
    if isinstance(value, (list, tuple)):
        return any(needs_temp(item) for item in value)
    return False


def reset():
    VLogic.events = []
    VLogic.calls = []
    VLogic.frames = {}


builtins.__vlc__ = VLogic
failed_imports = {}
for mod, owner, name, key, args, config in json.load(open("vlc_cases.json", encoding="utf-8")):
    reset()
    # Named trees belong to this case, including both constructor and method.
    VLogic.fixture_roots = {}
    materialized = args
    stage = "import"
    counts = {}
    before = {}
    out = {}
    try:
        if config.get("module"):
            if config.get("observe"):
                before = compact(materialized)
            stage = "module"
            if CASE_SECONDS:
                signal.setitimer(signal.ITIMER_REAL, CASE_SECONDS)
            VLogic.hit(">" + key.split("/")[0])
            try:
                runpy.run_module(mod, run_name="__main__" if config.get("main") else mod)
                out = {"actual": None}
            finally:
                VLogic.hit("<" + key.split("/")[0])
        else:
            if mod not in failed_imports:
                try:
                    target = importlib.import_module(mod)
                except ImportError as e:
                    failed_imports[mod] = type(e).__name__ + ": " + str(e.name or mod)
            if mod in failed_imports:
                out = {"error": failed_imports[mod]}
            else:
                namespace = vars(target)
                stage = "constructor"
                if CASE_SECONDS:
                    signal.setitimer(signal.ITIMER_REAL, CASE_SECONDS)
                with (
                    tempfile.TemporaryDirectory()
                    if config.get("constructor")
                    or needs_temp(args)
                    or needs_temp(config.get("kwargs", {}))
                    or needs_temp(config.get("constructor_kwargs", {}))
                    else contextlib.nullcontext() as folder
                ):
                    if owner:
                        target = getattr(target, owner)
                        if not isinstance(
                            inspect.getattr_static(target, name), (classmethod, staticmethod)
                        ):
                            target = target(
                                *(fixture(a, counts, folder, namespace) for a in config.get("constructor", [])),
                                **{
                                    k: fixture(v, counts, folder, namespace)
                                    for k, v in config.get("constructor_kwargs", {}).items()
                                },
                            )
                    func = getattr(target, name)
                    reset()
                    stage = "binding"
                    materialized = [fixture(a, counts, folder, namespace) for a in args]
                    positional = materialized.copy()
                    if config.get("varargs"):
                        tail = positional.pop()
                        if not isinstance(tail, list):
                            raise TypeError("varargs requires an array")
                        positional.extend(tail)
                    named = {k: fixture(v, counts, folder, namespace) for k, v in config.get("kwargs", {}).items()}
                    inspect.signature(func).bind(*positional, **named)
                    if config.get("observe"):
                        before = compact(materialized)
                    stage = "call"
                    value = func(*positional, **named)
                    # Call arguments have already been materialized.

                    if inspect.isawaitable(value):
                        value = asyncio.run(value)
                    if inspect.isgenerator(value):
                        value = list(value)
                    stage = "encode"
                    out = {"actual": json.loads(json.dumps(value, allow_nan=False, default=encode_value))}
    except CaseTimeout:
        out = {"error": "VLC_CASE_TIMEOUT"}
    except BaseException as e:
        error = type(e).__name__
        if isinstance(e, ImportError) and e.name:
            # A dependency may be imported only on one path, after entry.
            # Keep the diagnostic local to this case, outside the product oracle.
            stage, error = "environment", error + ": " + str(e.name)
        cause = e
        seen_causes = set()
        while cause is not None and id(cause) not in seen_causes:
            seen_causes.add(id(cause))
            if isinstance(cause, FileNotFoundError) and cause.filename == "git" and not shutil.which("git"):
                stage, error = "environment", "missing executable git"
                break
            cause = cause.__cause__ or (None if cause.__suppress_context__ else cause.__context__)
            if cause is e:
                break
        out = {"error": error}
        code = getattr(e, "code", None)
        if type(code) in (int, str):
            out["code"] = code
    finally:
        if CASE_SECONDS:
            signal.setitimer(signal.ITIMER_REAL, 0)
    if "error" in out:
        out["stage"] = stage
    if VLogic.calls:
        out["calls"] = VLogic.calls
    if config.get("observe"):
        out["effects"] = {"calls": counts}
        after = compact(materialized)
        if before and after:
            out["effects"].update(before=before["value"], after=after["value"])
        elif config.get("observe_values", True):
            out["observation_error"] = True
    print("__VLC__" + json.dumps([key, VLogic.events, out], allow_nan=False))
