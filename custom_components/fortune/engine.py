"""Pure-Python re-implementation of BSD/fortune-mod ``fortune(6)``.

No Home Assistant imports here, so the module can be tested and used on its own.

Supported, following the fortune(6) man page:

    -a   choose from all lists (inoffensive + offensive)
    -o   offensive fortunes only (fortune-mod extension)
    -c   show the cookie file a fortune came from
    -e   consider all fortune files to be of equal size
    -f   print the list of files that would be searched
    -l   long fortunes only
    -s   short fortunes only
    -n   length limit between short and long (default 160)
    -m   print all fortunes matching a basic regular expression
    -i   ignore case for -m
    -w   wait time derived from the length of the fortune
    [n%] file/dir/all   explicit sources, optionally with probabilities

Databases use the classic strfile(1) format: a text file with fortunes
separated by lines holding only the delimiter (normally ``%``) and a
``<name>.dat`` index file next to it.  As the man page says, a text file
without its ``.dat`` file is ignored, so deleting the ``.dat`` disables a
database while keeping the text.
"""

from __future__ import annotations

import codecs
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
import os
import random
import re
import struct
from typing import Any

STRFILE_VERSION = 2
STR_RANDOM = 0x1
STR_ORDERED = 0x2
STR_ROTATED = 0x4
STR_COMMENTS = 0x8

HEADER = struct.Struct(">IIIIIc3x")  # version, numstr, longlen, shortlen, flags, delim
OFFSET = struct.Struct(">I")

DEFAULT_SHORT_LENGTH = 160  # SLEN in fortune.c
CHARS_PER_SECOND = 20  # CPERS in fortune.c
MIN_WAIT = 6  # MINW in fortune.c
OFFENSIVE_DIR = "off"


class FortuneError(Exception):
    """Raised for anything fortune(6) would complain about on stderr.

    ``key`` is a stable translation key, ``placeholders`` fill the message.
    """

    def __init__(self, key: str, **placeholders: str) -> None:
        """Store the translation key and its placeholders."""
        self.key = key
        self.placeholders = {k: str(v) for k, v in placeholders.items()}
        super().__init__(f"{key}: {self.placeholders}")


# --------------------------------------------------------------------------- #
# strfile
# --------------------------------------------------------------------------- #
def _split_records(raw: bytes, delim: bytes) -> list[tuple[int, int]]:
    """Return (start, end) byte spans of every non-empty record."""
    spans: list[tuple[int, int]] = []
    pos = 0
    start = 0
    size = len(raw)
    while pos < size:
        nl = raw.find(b"\n", pos)
        line_end = size if nl == -1 else nl + 1
        line = raw[pos:line_end].rstrip(b"\r\n")
        if line == delim:
            if raw[start:pos].strip():
                spans.append((start, line_end))
            start = line_end
        pos = line_end
    if raw[start:].strip():
        spans.append((start, size))
    return spans


def strfile(
    text_path: str, dat_path: str | None = None, *, rotated: bool = False, delim: str = "%"
) -> dict[str, Any]:
    """Create the ``.dat`` index of a text file, like the classic strfile command.

    Offsets point at the start of every fortune; the last offset is the end of
    the last record.  Empty records are skipped.
    """
    dat_path = dat_path or text_path + ".dat"
    with open(text_path, "rb") as fh:
        raw = fh.read()
    d = delim.encode()
    spans = _split_records(raw, d)
    if not spans:
        raise FortuneError("no_fortunes_in_file", file=text_path)
    offsets: list[int] = []
    lengths: list[int] = []
    for s, e in spans:
        offsets.append(s)
        lengths.append(len(_strip_delim(raw[s:e], d)))
    offsets.append(spans[-1][1])
    flags = STR_ROTATED if rotated else 0
    with open(dat_path, "wb") as fh:
        fh.write(HEADER.pack(STRFILE_VERSION, len(spans), max(lengths), min(lengths), flags, d))
        for off in offsets:
            fh.write(OFFSET.pack(off))
    return {
        "numstr": len(spans),
        "longlen": max(lengths),
        "shortlen": min(lengths),
        "dat": dat_path,
    }


def _strip_delim(chunk: bytes, delim: bytes) -> bytes:
    """Text of a record: everything up to the first delimiter line.

    fortune reads lines until it meets the delimiter, so this also copes with
    records that strfile skipped because they were empty.
    """
    out: list[bytes] = []
    for line in chunk.split(b"\n"):
        if line.rstrip(b"\r") == delim:
            break
        out.append(line)
    while out and not out[-1].strip():
        out.pop()
    return b"\n".join(out) + b"\n" if out else b""


# --------------------------------------------------------------------------- #
# Database file
# --------------------------------------------------------------------------- #
@dataclass
class FortuneFile:
    """One strfile database (text file + .dat)."""

    path: str
    name: str  # display name relative to its root, e.g. "art" or "off/art"
    offensive: bool
    numstr: int = 0
    longlen: int = 0
    shortlen: int = 0
    flags: int = 0
    delim: bytes = b"%"
    _offsets: list[int] | None = field(default=None, repr=False)
    _lengths: list[int] | None = field(default=None, repr=False)

    @classmethod
    def open(cls, path: str, name: str, offensive: bool) -> FortuneFile:
        """Read the header of ``path.dat``."""
        with open(path + ".dat", "rb") as fh:
            head = fh.read(HEADER.size)
        if len(head) < HEADER.size:
            raise FortuneError("bad_dat_file", file=path + ".dat")
        version, numstr, longlen, shortlen, flags, delim = HEADER.unpack(head)
        if version not in (1, 2):
            raise FortuneError("bad_dat_file", file=path + ".dat")
        return cls(path, name, offensive, numstr, longlen, shortlen, flags, delim)

    @property
    def offsets(self) -> list[int]:
        """Offsets of all fortunes plus the end of the last one."""
        if self._offsets is None:
            with open(self.path + ".dat", "rb") as fh:
                fh.seek(HEADER.size)
                data = fh.read(OFFSET.size * (self.numstr + 1))
            self._offsets = [OFFSET.unpack_from(data, i * 4)[0] for i in range(len(data) // 4)]
            if len(self._offsets) < self.numstr + 1:
                # some strfile versions omit the final offset; use the file size
                self._offsets.append(os.path.getsize(self.path))
        return self._offsets

    def length(self, idx: int) -> int:
        """Byte length of fortune ``idx`` (with its final newline, as fortune counts)."""
        return self.all_lengths()[idx]

    def raw(self, idx: int) -> bytes:
        """Raw bytes of record ``idx`` including its delimiter."""
        o = self.offsets
        with open(self.path, "rb") as fh:
            fh.seek(o[idx])
            return fh.read(o[idx + 1] - o[idx])

    def text(self, idx: int) -> str:
        """Return the decoded text of fortune ``idx``."""
        chunk = _strip_delim(self.raw(idx), self.delim)
        if self.flags & STR_COMMENTS:
            dd = self.delim * 2
            chunk = b"\n".join(ln for ln in chunk.split(b"\n") if not ln.startswith(dd))
        try:
            txt = chunk.decode("utf-8")
        except UnicodeDecodeError:
            txt = chunk.decode("latin-1")
        if self.flags & STR_ROTATED:
            txt = codecs.encode(txt, "rot13")
        return txt

    def all_lengths(self) -> list[int]:
        """Lengths of all fortunes, read once from the text file."""
        if self._lengths is None:
            o = self.offsets
            with open(self.path, "rb") as fh:
                raw = fh.read()
            self._lengths = [
                len(_strip_delim(raw[o[i] : o[i + 1]], self.delim)) for i in range(self.numstr)
            ]
        return self._lengths

    def qualifying(self, short_only: bool, long_only: bool, slen: int) -> list[int]:
        """Indexes of the fortunes allowed by -s / -l / -n."""
        if not short_only and not long_only:
            return list(range(self.numstr))
        if short_only and self.shortlen > slen:
            return []
        if long_only and self.longlen <= slen:
            return []
        return [
            i for i, n in enumerate(self.all_lengths()) if (n <= slen if short_only else n > slen)
        ]


# --------------------------------------------------------------------------- #
# Selection tree
# --------------------------------------------------------------------------- #
@dataclass
class Node:
    """A file, or a directory with child files, plus its probability."""

    name: str
    percent: float | None
    file: FortuneFile | None = None
    children: list[Node] = field(default_factory=list)
    count: int = 0  # number of (qualifying) fortunes below this node

    def files(self) -> Iterator[FortuneFile]:
        """All database files below this node."""
        if self.file:
            yield self.file
        for c in self.children:
            yield from c.files()


@dataclass
class Fortune:
    """One drawn fortune."""

    text: str
    file: str
    path: str
    index: int
    length: int
    offensive: bool

    @property
    def wait_seconds(self) -> int:
        """Seconds to wait for -w, as fortune.c computes them."""
        return max(self.length // CHARS_PER_SECOND, MIN_WAIT)

    def formatted(self, show_file: bool = False) -> str:
        """Text as fortune prints it, with -c the cookie file first."""
        return f"({self.file})\n%\n{self.text}" if show_file else self.text

    def as_dict(self, show_file: bool = False) -> dict[str, Any]:
        """Serializable form."""
        return {
            "text": self.text.rstrip("\n"),
            "file": self.file,
            "index": self.index,
            "length": self.length,
            "offensive": self.offensive,
            "wait_seconds": self.wait_seconds,
            "formatted": self.formatted(show_file).rstrip("\n"),
        }


@dataclass
class Options:
    """Command line options of fortune."""

    all_forts: bool = False  # -a
    offensive: bool = False  # -o
    equal: bool = False  # -e
    short_only: bool = False  # -s
    long_only: bool = False  # -l
    length: int = DEFAULT_SHORT_LENGTH  # -n
    ignore_case: bool = False  # -i
    sources: list[str] = field(default_factory=list)  # [n%] file/dir/all ...

    def validate(self) -> None:
        """Reject combinations fortune rejects."""
        if self.short_only and self.long_only:
            raise FortuneError("short_and_long")
        if self.length < 1:
            raise FortuneError("bad_length")


def parse_sources(spec: str | Iterable[str] | None) -> list[str]:
    """Split ``"90% funny 10% not-funny"`` into fortune's argument list."""
    if not spec:
        return []
    if isinstance(spec, str):
        return spec.split()
    out: list[str] = []
    for s in spec:
        out.extend(str(s).split())
    return out


_PCT = re.compile(r"^(\d+(?:\.\d+)?)%(.*)$")


class FortuneLibrary:
    """All databases below a list of root directories.

    Every root is laid out like ``/usr/share/games/fortunes``: inoffensive
    databases at the top and offensive ones in an ``off/`` subdirectory.
    Earlier roots win when names collide.
    """

    def __init__(self, roots: list[str], rng: random.Random | None = None) -> None:
        """Use the given root directories, earlier ones first."""
        self.roots = [os.path.abspath(r) for r in roots if r]
        self.rng = rng or random.SystemRandom()
        self._cache: dict[str, FortuneFile] = {}

    # ---- discovery ------------------------------------------------------- #
    def reload(self) -> None:
        """Forget cached headers, e.g. after strfile."""
        self._cache.clear()

    def _inside_roots(self, path: str) -> bool:
        """Tell whether path, with symlinks resolved, lies inside one of the roots."""
        real = os.path.realpath(path)
        for root in self.roots:
            real_root = os.path.realpath(root)
            if real == real_root or real.startswith(real_root + os.sep):
                return True
        return False

    def _file(self, path: str, name: str, offensive: bool) -> FortuneFile | None:
        if not self._inside_roots(path) or not self._inside_roots(path + ".dat"):
            return None
        if not (os.path.isfile(path) and os.path.isfile(path + ".dat")):
            return None
        key = os.path.abspath(path)
        f = self._cache.get(key)
        if f is None:
            f = FortuneFile.open(path, name, offensive)
            self._cache[key] = f
        return f

    def _dir_files(self, path: str, prefix: str, offensive: bool) -> list[FortuneFile]:
        out: list[FortuneFile] = []
        if not self._inside_roots(path):
            return out
        try:
            entries = sorted(os.listdir(path))
        except OSError:
            return out
        for e in entries:
            if e.endswith((".dat", ".u8", ".txt.dat")) or e.startswith("."):
                continue
            full = os.path.join(path, e)
            if os.path.isfile(full):
                f = self._file(full, f"{prefix}{e}", offensive)
                if f and f.numstr:
                    out.append(f)
        return out

    def standard_files(self, opts: Options) -> list[FortuneFile]:
        """Return what fortune uses without file arguments (or with ``all``)."""
        seen: set[str] = set()
        out: list[FortuneFile] = []
        want_normal = not opts.offensive or opts.all_forts
        want_off = opts.offensive or opts.all_forts
        for root in self.roots:
            if want_normal:
                for f in self._dir_files(root, "", False):
                    if f.name not in seen:
                        seen.add(f.name)
                        out.append(f)
            if want_off:
                for f in self._dir_files(
                    os.path.join(root, OFFENSIVE_DIR), f"{OFFENSIVE_DIR}/", True
                ):
                    if f.name not in seen:
                        seen.add(f.name)
                        out.append(f)
        return out

    def catalog(self) -> list[tuple[str, int, bool]]:
        """Name, number of fortunes and offensive flag of every database."""
        return [
            (f.name, f.numstr, f.offensive) for f in self.standard_files(Options(all_forts=True))
        ]

    def all_names(self) -> list[str]:
        """Names of all databases, offensive ones included."""
        return [f.name for f in self.standard_files(Options(all_forts=True))]

    def _resolve(self, spec: str, opts: Options) -> Node:
        if spec == "all":
            files = self.standard_files(opts)
            return Node("all", None, children=[Node(f.name, None, file=f) for f in files])

        candidates: list[tuple[str, str, bool]] = []  # (path, name, offensive)
        clean = spec.replace("\\", "/")
        parts = clean.split("/")
        if (
            os.path.isabs(spec)
            or clean.startswith("/")
            or os.path.splitdrive(spec)[0]
            or ".." in parts
        ):
            # Sources name databases inside the library roots only; absolute
            # paths and ".." could reach any file on the system.
            raise FortuneError("unknown_source", source=spec)
        clean = clean.strip("/")
        explicit_off = clean.startswith(OFFENSIVE_DIR + "/") or clean == OFFENSIVE_DIR
        for root in self.roots:
            if explicit_off:
                candidates.append((os.path.join(root, clean), clean, True))
                continue
            if not opts.offensive or opts.all_forts:
                candidates.append((os.path.join(root, clean), clean, False))
            if opts.offensive or opts.all_forts:
                candidates.append(
                    (os.path.join(root, OFFENSIVE_DIR, clean), f"{OFFENSIVE_DIR}/{clean}", True)
                )

        found: list[Node] = []
        names: set[str] = set()
        for path, name, off in candidates:
            if name in names:
                continue
            if os.path.isdir(path):
                kids = self._dir_files(path, name.rstrip("/") + "/", off)
                if kids:
                    names.add(name)
                    found.append(
                        Node(name, None, children=[Node(k.name, None, file=k) for k in kids])
                    )
            else:
                f = self._file(path, name, off)
                if f:
                    names.add(name)
                    found.append(Node(name, None, file=f))
        if not found:
            raise FortuneError("unknown_source", source=spec)
        if len(found) == 1:
            return found[0]
        # -a with a plain name: normal and offensive file together, like fortune-mod
        return Node(spec, None, children=found)

    # ---- probability tree ------------------------------------------------- #
    def build(self, opts: Options) -> Node:
        """Resolve the sources and compute all probabilities."""
        opts.validate()
        args = parse_sources(opts.sources)
        root = Node("", 100.0)
        if not args:
            files = self.standard_files(opts)
            root.children = [Node(f.name, None, file=f) for f in files]
        else:
            pending: float | None = None
            i = 0
            while i < len(args):
                a = args[i]
                m = _PCT.match(a)
                if m:
                    if pending is not None:
                        raise FortuneError("bad_percent", value=a)
                    pct = float(m.group(1))
                    if pct > 100:
                        raise FortuneError("bad_percent", value=a)
                    if m.group(2):
                        node = self._resolve(m.group(2), opts)
                        node.percent = pct
                        root.children.append(node)
                    else:
                        pending = pct
                    i += 1
                    continue
                node = self._resolve(a, opts)
                node.percent = pending
                pending = None
                root.children.append(node)
                i += 1
            if pending is not None:
                raise FortuneError("bad_percent", value=args[-1])
        if not root.children:
            raise FortuneError("no_databases")
        self._count(root, opts)
        self._distribute(root, opts, top=True)
        return root

    def _count(self, node: Node, opts: Options) -> int:
        if node.file:
            node.count = len(node.file.qualifying(opts.short_only, opts.long_only, opts.length))
        else:
            node.count = sum(self._count(c, opts) for c in node.children)
        return node.count

    def _distribute(self, node: Node, opts: Options, top: bool = False) -> None:
        kids = node.children
        if top:
            fixed = sum(c.percent for c in kids if c.percent is not None)
            free = [c for c in kids if c.percent is None]
            if fixed > 100:
                raise FortuneError("percent_over", total=f"{fixed:g}")
            if free and fixed >= 100:
                raise FortuneError("percent_no_room")
            if not free and fixed < 100:
                raise FortuneError("percent_under", total=f"{fixed:g}")
            rest = 100.0 - fixed
        else:
            free = kids
            rest = node.percent or 0.0
        live = [c for c in free if c.count > 0]
        if opts.equal:
            for c in free:
                c.percent = rest / len(live) if c in live else 0.0
        else:
            total = sum(c.count for c in live)
            for c in free:
                c.percent = rest * c.count / total if total and c in live else 0.0
        for c in kids:
            if c.children:
                self._distribute(c, opts)

    # ---- the three things fortune does ----------------------------------- #
    def get(self, opts: Options | None = None) -> Fortune:
        """Draw a random fortune: plain ``fortune``."""
        opts = opts or Options()
        root = self.build(opts)
        node = root
        while not node.file:
            choices = [c for c in node.children if c.count > 0 and (c.percent or 0) > 0]
            if not choices:
                raise FortuneError("no_matching_fortunes", length=str(opts.length))
            node = self.rng.choices(choices, weights=[c.percent or 0.0 for c in choices])[0]
        f = node.file
        idx = self.rng.choice(f.qualifying(opts.short_only, opts.long_only, opts.length))
        return Fortune(f.text(idx), f.name, f.path, idx, f.length(idx), f.offensive)

    def list_files(self, opts: Options | None = None) -> list[dict[str, Any]]:
        """Equivalent of ``fortune -f``: flattened tree with percentages."""
        opts = opts or Options()
        root = self.build(opts)
        out: list[dict[str, Any]] = []

        def walk(n: Node, depth: int) -> None:
            for c in n.children:
                out.append(
                    {
                        "name": c.name,
                        "percent": round(c.percent or 0.0, 2),
                        "fortunes": c.count,
                        "depth": depth,
                        "type": "file" if c.file else "directory",
                        "offensive": bool(c.file and c.file.offensive),
                    }
                )
                walk(c, depth + 1)

        walk(root, 0)
        return out

    @staticmethod
    def format_file_list(entries: list[dict[str, Any]]) -> str:
        """Render ``list_files`` output like fortune -f."""
        return "\n".join(
            f"{'    ' * (e['depth'] + 1)}{e['percent']:6.2f}% {e['name']}" for e in entries
        )

    def search(
        self, pattern: str, opts: Options | None = None, limit: int | None = None
    ) -> tuple[list[Fortune], int]:
        """``fortune -m``: all fortunes matching a basic regular expression.

        Returns (matches up to ``limit``, total number of matches).
        """
        opts = opts or Options()
        rx = compile_bre(pattern, opts.ignore_case)
        root = self.build(opts)
        hits: list[Fortune] = []
        total = 0
        seen: set[str] = set()
        for f in root.files():
            if f.path in seen:
                continue
            seen.add(f.path)
            for idx in f.qualifying(opts.short_only, opts.long_only, opts.length):
                txt = f.text(idx)
                if rx.search(txt):
                    total += 1
                    if limit is None or len(hits) < limit:
                        hits.append(Fortune(txt, f.name, f.path, idx, f.length(idx), f.offensive))
        return hits, total

    def stats(self) -> dict[str, int]:
        """Count files and fortunes."""
        files = self.standard_files(Options(all_forts=True))
        return {
            "files": len(files),
            "fortunes": sum(f.numstr for f in files),
            "offensive_files": sum(1 for f in files if f.offensive),
            "offensive_fortunes": sum(f.numstr for f in files if f.offensive),
        }


# --------------------------------------------------------------------------- #
# Basic regular expressions (grep -G) -> Python re
# --------------------------------------------------------------------------- #
_POSIX_CLASSES = {
    "alpha": "a-zA-Z",
    "digit": "0-9",
    "alnum": "a-zA-Z0-9",
    "upper": "A-Z",
    "lower": "a-z",
    "space": r" \t\n\r\f\v",
    "blank": r" \t",
    "punct": r"!-/:-@\[-`{-~",
    "xdigit": "0-9A-Fa-f",
    "cntrl": r"\x00-\x1f\x7f",
    "print": r" -~",
    "graph": r"!-~",
    "word": r"\w",
}


def bre_to_python(pattern: str) -> str:
    """Translate a POSIX basic regular expression (with GNU extensions).

    In a BRE ``( ) { } | + ?`` are literals and their backslashed forms are
    operators - the opposite of Python.
    """
    out: list[str] = []
    i, n = 0, len(pattern)
    while i < n:
        c = pattern[i]
        if c == "\\" and i + 1 < n:
            nxt = pattern[i + 1]
            if nxt in "(){}|+?":
                out.append(nxt)
            elif nxt in "<>":
                out.append(r"\b")
            elif nxt.isdigit() or nxt in "wWsSbB.*[]^$\\/":
                out.append("\\" + nxt)
            else:
                out.append(re.escape(nxt))
            i += 2
            continue
        if c in "(){}|+?":
            out.append("\\" + c)
        elif c == "[":
            cls, i = _bracket(pattern, i)
            out.append(cls)
            continue
        elif c == "*" and (not out or out[-1] in ("(", "|", "^")):
            out.append(r"\*")  # leading * is literal in a BRE
        else:
            out.append(c)
        i += 1
    return "".join(out)


def _bracket(pattern: str, start: int) -> tuple[str, int]:
    """Translate the bracket expression starting at ``start``.

    Returns the Python class and the index after the closing ``]``.
    """
    n = len(pattern)
    k = start + 1
    buf = ["["]
    if k < n and pattern[k] == "^":
        buf.append("^")
        k += 1
    first = True
    while k < n:
        ch = pattern[k]
        if ch == "]" and not first:
            buf.append("]")
            return "".join(buf), k + 1
        if pattern.startswith("[:", k):
            end = pattern.find(":]", k + 2)
            if end != -1:
                buf.append(_POSIX_CLASSES.get(pattern[k + 2 : end], ""))
                k = end + 2
                first = False
                continue
        buf.append("\\" + ch if ch in "\\[]^" and not (ch == "^" and not first) else ch)
        k += 1
        first = False
    raise FortuneError("bad_pattern", pattern=pattern, error="unmatched [")


def compile_bre(pattern: str, ignore_case: bool = False) -> re.Pattern[str]:
    """Compile a basic regular expression."""
    try:
        return re.compile(bre_to_python(pattern), re.IGNORECASE if ignore_case else 0)
    except re.error as err:
        raise FortuneError("bad_pattern", pattern=pattern, error=str(err)) from err
