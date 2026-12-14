"""Tests of the fortune(6) engine."""

from __future__ import annotations

import codecs
import os
from pathlib import Path
import random

import pytest

from custom_components.fortune.engine import (
    STR_COMMENTS,
    FortuneError,
    FortuneFile,
    FortuneLibrary,
    Options,
    bre_to_python,
    compile_bre,
    parse_sources,
    strfile,
)


def _db(path: Path, fortunes: list[str], rotated: bool = False) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "%\n".join(f + "\n" for f in fortunes)
    path.write_text(codecs.encode(text, "rot13") if rotated else text, encoding="utf-8")
    strfile(str(path), rotated=rotated)
    return path


@pytest.fixture
def lib(tmp_path: Path) -> FortuneLibrary:
    """funny is twice as big as not-funny, like in the man page."""
    root = tmp_path / "fortunes"
    _db(root / "funny", ["f1", "f2", "f3", "f4"])
    _db(root / "not-funny", ["n1", "n2"])
    _db(root / "long", ["x" * 200, "short one"])
    _db(root / "dir" / "a", ["a1"])
    _db(root / "dir" / "b", ["b1", "b2", "b3"])
    _db(root / "off" / "funny", ["rude1", "rude2"], rotated=True)
    (root / "disabled").write_text("ignored\n%\n")  # no .dat → ignored
    return FortuneLibrary([str(root)], random.Random(4))


def _pct(entries: list[dict], name: str) -> float:
    return next(e["percent"] for e in entries if e["name"] == name)


def test_man_page_examples(lib: FortuneLibrary) -> None:
    """The examples from the man page."""
    files = lib.list_files(Options(sources=["funny", "not-funny"]))
    assert _pct(files, "funny") == pytest.approx(66.67)
    files = lib.list_files(Options(sources=parse_sources("90% funny 10% not-funny")))
    assert _pct(files, "funny") == 90 and _pct(files, "not-funny") == 10
    files = lib.list_files(Options(sources=["90%", "funny", "not-funny"]))
    assert _pct(files, "not-funny") == 10
    files = lib.list_files(Options(equal=True, sources=["funny", "not-funny"]))
    assert _pct(files, "funny") == 50
    files = lib.list_files(Options(sources=["50%funny", "dir"]))
    assert _pct(files, "dir/b") == 37.5
    assert "50.00% funny" in FortuneLibrary.format_file_list(files)


def test_default_and_all(lib: FortuneLibrary) -> None:
    """Without args only inoffensive files; -a adds, -o restricts to off/."""
    assert {e["name"] for e in lib.list_files()} == {"funny", "not-funny", "long"}
    names = {e["name"] for e in lib.list_files(Options(all_forts=True))}
    assert "off/funny" in names
    assert {e["name"] for e in lib.list_files(Options(offensive=True))} == {"off/funny"}
    # -a with a plain name gives both the normal and the offensive file
    entries = lib.list_files(Options(all_forts=True, sources=["funny"]))
    assert {e["name"] for e in entries} == {"funny", "off/funny"}
    entries = lib.list_files(Options(sources=["all"]))
    assert {e["name"] for e in entries} == {"all", "funny", "not-funny", "long"}
    assert lib.all_names()[-1] == "off/funny"
    assert ("off/funny", 2, True) in lib.catalog()


def test_get_rotated_and_cookie(lib: FortuneLibrary) -> None:
    """Offensive fortunes are stored ROT13 and decoded on output."""
    fortune = lib.get(Options(offensive=True))
    assert fortune.text.startswith("rude")
    assert fortune.offensive
    assert fortune.formatted(True).startswith("(off/funny)\n%\n")
    data = fortune.as_dict(True)
    assert data["wait_seconds"] == 6
    assert data["text"] in ("rude1", "rude2")


def test_short_long(lib: FortuneLibrary) -> None:
    """-s / -l / -n."""
    long_one = lib.get(Options(long_only=True, sources=["long"]))
    assert long_one.length == 201 and long_one.wait_seconds == 10  # fortune counts the newline
    assert lib.get(Options(short_only=True, sources=["long"])).text == "short one\n"
    with pytest.raises(FortuneError) as err:
        lib.get(Options(short_only=True, length=1))
    assert err.value.key == "no_matching_fortunes"
    with pytest.raises(FortuneError):
        lib.get(Options(long_only=True, length=10000))
    with pytest.raises(FortuneError, match="short_and_long"):
        lib.get(Options(short_only=True, long_only=True))
    with pytest.raises(FortuneError, match="bad_length"):
        lib.get(Options(length=0))


@pytest.mark.parametrize(
    ("sources", "key"),
    [
        (["nope"], "unknown_source"),
        (["101%", "funny"], "bad_percent"),
        (["50%", "60%", "funny"], "bad_percent"),
        (["funny", "50%"], "bad_percent"),
        (["60%funny", "60%not-funny"], "percent_over"),
        (["40%funny", "40%not-funny"], "percent_under"),
        (["100%funny", "not-funny"], "percent_no_room"),
        (["disabled"], "unknown_source"),
    ],
)
def test_bad_sources(lib: FortuneLibrary, sources: list[str], key: str) -> None:
    """Errors fortune would print."""
    with pytest.raises(FortuneError) as err:
        lib.get(Options(sources=sources))
    assert err.value.key == key


def test_explicit_paths(lib: FortuneLibrary, tmp_path: Path) -> None:
    """off/ names work; nothing outside the library roots can be reached."""
    assert lib.get(Options(sources=["off/funny"])).offensive
    assert lib.get(Options(sources=["off"])).offensive


def test_no_databases(tmp_path: Path) -> None:
    """An empty library."""
    with pytest.raises(FortuneError, match="no_databases"):
        FortuneLibrary([str(tmp_path / "missing")]).get()


def test_search(lib: FortuneLibrary) -> None:
    """-m / -i, honouring -s and -a."""
    hits, total = lib.search("F[0-9]", Options(ignore_case=True))
    assert total == 4 and hits[0].text == "f1\n"
    hits, total = lib.search("rude", Options(all_forts=True), limit=1)
    assert total == 2 and len(hits) == 1
    assert lib.search("F1", Options())[1] == 0
    # a file named twice is searched once
    assert lib.search("f1", Options(sources=["funny", "funny"]))[1] == 1
    with pytest.raises(FortuneError, match="bad_pattern"):
        lib.search("a\\(", Options())


def test_stats_and_reload(lib: FortuneLibrary) -> None:
    """Statistics."""
    assert lib.stats() == {
        "files": 4,
        "fortunes": 10,
        "offensive_files": 1,
        "offensive_fortunes": 2,
    }
    lib.reload()
    assert lib.stats()["files"] == 4


def test_strfile_format(tmp_path: Path) -> None:
    """The .dat file is strfile-compatible and handles odd input."""
    path = tmp_path / "x"
    path.write_bytes(b"one\n%\n\n%\ntwo\nlines\n%\nlast without delimiter")
    result = strfile(str(path))
    assert result["numstr"] == 3
    f = FortuneFile.open(str(path), "x", False)
    assert [f.text(i) for i in range(3)] == ["one\n", "two\nlines\n", "last without delimiter\n"]
    assert f.all_lengths() == [4, 10, 23]
    assert f.length(1) == 10
    empty = tmp_path / "empty"
    empty.write_text("%\n%\n")
    with pytest.raises(FortuneError, match="no_fortunes_in_file"):
        strfile(str(empty))


def test_latin1_comments_and_bad_dat(tmp_path: Path) -> None:
    """Latin-1 text, STR_COMMENTS and broken index files."""
    path = tmp_path / "l1"
    path.write_bytes("Gr\xfc\xdfe\n%%comment\n%\n".encode("latin-1"))
    strfile(str(path))
    raw = bytearray((tmp_path / "l1.dat").read_bytes())
    raw[19] |= STR_COMMENTS
    (tmp_path / "l1.dat").write_bytes(bytes(raw))
    f = FortuneFile.open(str(path), "l1", False)
    assert f.text(0) == "Grüße\n"
    # an index without the final offset falls back to the file size
    (tmp_path / "l1.dat").write_bytes(bytes(raw[:28]))
    f = FortuneFile.open(str(path), "l1", False)
    assert f.offsets[-1] == os.path.getsize(path)
    (tmp_path / "l1.dat").write_bytes(b"short")
    with pytest.raises(FortuneError, match="bad_dat_file"):
        FortuneFile.open(str(path), "l1", False)
    (tmp_path / "l1.dat").write_bytes(b"\x00\x00\x00\x09" + bytes(20))
    with pytest.raises(FortuneError, match="bad_dat_file"):
        FortuneFile.open(str(path), "l1", False)


@pytest.mark.parametrize(
    ("bre", "python"),
    [
        (r"foo\(bar\)\{2\}", "foo(bar){2}"),
        ("a(b)+?|c", r"a\(b\)\+\?\|c"),
        ("[]abc]", r"[\]abc]"),
        ("[^[:digit:]x]", "[^0-9x]"),
        (r"\<the\>", r"\bthe\b"),
        ("*star", r"\*star"),
        (r"x\|y", "x|y"),
        ("[a^]", "[a^]"),
        (r"a\.b\-", r"a\.b\-"),
        ("[[:nope:]]", "[]"),
        ("[a[]", r"[a\[]"),
    ],
)
def test_bre(bre: str, python: str) -> None:
    """Basic regular expressions become Python regexes."""
    assert bre_to_python(bre) == python


def test_bre_errors() -> None:
    """Broken brackets and patterns."""
    with pytest.raises(FortuneError):
        bre_to_python("[abc")
    assert compile_bre("CAT", ignore_case=True).search("a cat")


def test_parse_sources() -> None:
    """Source strings and lists."""
    assert parse_sources(None) == []
    assert parse_sources("90% a  b") == ["90%", "a", "b"]
    assert parse_sources(["90% a", "b"]) == ["90%", "a", "b"]


def test_bundled_databases() -> None:
    """The bundled fortune-mod databases are complete and readable."""
    root = os.path.join(
        os.path.dirname(__file__), "..", "custom_components", "fortune", "databases"
    )
    lib = FortuneLibrary([root])
    stats = lib.stats()
    assert stats["files"] == 71 and stats["offensive_files"] == 26
    assert stats["fortunes"] > 20000
    assert "Ferengi Rule of Acquisition" in lib.get(Options(sources=["rules-of-acquisition"])).text
    off = lib.get(Options(offensive=True))
    assert off.offensive and off.text.strip()


@pytest.mark.parametrize(
    "source",
    [
        "ABSOLUTE",
        "../outside/secret",
        "../outside",
        "dir/../../outside/secret",
        "off/../../outside/secret",
        "..\\outside\\secret",
        "..",
    ],
)
def test_sources_stay_inside_roots(lib: FortuneLibrary, tmp_path: Path, source: str) -> None:
    """Absolute paths and '..' are rejected, even for files that exist."""
    outside = tmp_path / "outside"
    outside.mkdir()
    _db(outside / "secret", ["top secret"])
    if source == "ABSOLUTE":
        source = str(outside / "secret")
    for call in (
        lambda: lib.get(Options(sources=[source])),
        lambda: lib.list_files(Options(sources=[source])),
        lambda: lib.search("secret", Options(sources=[source])),
    ):
        with pytest.raises(FortuneError) as err:
            call()
        assert err.value.key == "unknown_source"
    # The legitimate databases still work.
    assert lib.get(Options(sources=["funny"])).text


def test_symlinks_out_of_roots_are_ignored(lib: FortuneLibrary, tmp_path: Path) -> None:
    """A symlink inside a root that points outside it is not followed."""
    outside = tmp_path / "outside"
    outside.mkdir()
    _db(outside / "secret", ["top secret"])
    root = tmp_path / "fortunes"
    (root / "link").symlink_to(outside / "secret")
    (root / "link.dat").symlink_to(outside / "secret.dat")
    (root / "linkdir").symlink_to(outside, target_is_directory=True)
    for name in ("link", "linkdir"):
        with pytest.raises(FortuneError):
            lib.get(Options(sources=[name]))
    assert "link" not in lib.all_names()
