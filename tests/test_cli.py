"""명령줄 도구 테스트."""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

from kr_corpname import __version__, match_key
from kr_corpname.cli import main


def run(argv: list[str]) -> tuple[int, str]:
    out = io.StringIO()
    code = main(argv, out=out)
    return code, out.getvalue()


def test_parse_outputs_json_lines() -> None:
    code, text = run(["parse", "㈜삼성전자", "Kakao Corp."])
    assert code == 0
    rows = [json.loads(line) for line in text.splitlines()]
    assert rows[0]["name"] == "삼성전자"
    assert rows[0]["form"] == "주식회사"
    assert rows[0]["position"] == "prefix"
    assert rows[0]["key"] == "삼성전자"
    assert rows[1]["english_suffix"] == "Corp."
    assert rows[1]["form"] is None


def test_normalize_and_key() -> None:
    assert run(["normalize", "삼성전자 ㈜", "--style", "suffix-full"])[1] == "삼성전자 주식회사\n"
    assert run(["key", "(주) LG 화학"])[1] == "lg화학\n"
    assert run(["key", "--keep-form", "사단법인 OO"])[1] == "사단법인:oo\n"


def test_reads_stdin(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("㈜카카오\n\n네이버(주)\n"))
    assert run(["normalize"])[1] == "(주)카카오\n(주)네이버\n"


def test_csv_adds_columns(tmp_path: Path) -> None:
    src = tmp_path / "in.csv"
    src.write_text(
        "번호,회사명\n1,㈜카카오\n2,네이버 주식회사\n3,\n4,삼성전자(주) 수원사업장\n",
        encoding="utf-8-sig",
    )
    dest = tmp_path / "out.csv"
    code, _ = run(["csv", str(src), "--column", "회사명", "-o", str(dest)])
    assert code == 0
    lines = dest.read_text(encoding="utf-8-sig").splitlines()
    assert lines[0] == "번호,회사명,회사명_정규화,회사명_키,회사명_법인형태,회사명_지점"
    assert lines[1] == "1,㈜카카오,(주)카카오,카카오,주식회사,"
    assert lines[2] == "2,네이버 주식회사,(주)네이버,네이버,주식회사,"
    assert lines[3] == "3,,,,,"
    assert (
        lines[4] == "4,삼성전자(주) 수원사업장,(주)삼성전자 수원사업장,삼성전자,주식회사,수원사업장"
    )


def test_csv_missing_column(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    src = tmp_path / "in.csv"
    src.write_text("이름\n㈜카카오\n", encoding="utf-8")
    code, _ = run(["csv", str(src), "--column", "회사명"])
    assert code == 2
    assert "회사명" in capsys.readouterr().err


def test_csv_cp949(tmp_path: Path) -> None:
    src = tmp_path / "in.csv"
    src.write_bytes("회사명\n삼성전자(주)\n".encode("cp949"))
    code, text = run(["csv", str(src), "--column", "회사명", "--encoding", "cp949"])
    assert code == 0
    assert "(주)삼성전자" in text


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_parse_reports_branch() -> None:
    row = json.loads(run(["parse", "(주)삼성전자 서울지점"])[1])
    assert row["branch"] == "서울지점"
    assert row["name"] == "삼성전자"
    row = json.loads(run(["parse", "--no-split-branch", "(주)삼성전자 서울지점"])[1])
    assert row["branch"] is None
    assert row["name"] == "삼성전자 서울지점"


def test_key_spell_letters_and_synonyms(tmp_path: Path) -> None:
    assert run(["key", "--spell-letters", "LG화학"])[1] == "엘지화학\n"
    book = tmp_path / "book.csv"
    book.write_text("별칭,대표명\nS-OIL,에쓰오일\n", encoding="utf-8-sig")
    assert run(["key", "--synonyms", str(book), "(주)S-OIL"])[1] == "에쓰오일\n"


def test_csv_with_synonyms(tmp_path: Path) -> None:
    book = tmp_path / "book.csv"
    book.write_text("별칭,대표명\n케이티앤지,KT&G\n", encoding="utf-8-sig")
    src = tmp_path / "in.csv"
    src.write_text("회사명\n케이티앤지(주)\nLG화학\n", encoding="utf-8-sig")
    code, text = run(
        ["csv", str(src), "--column", "회사명", "--synonyms", str(book), "--spell-letters"]
    )
    assert code == 0
    lines = text.splitlines()
    assert lines[1].split(",")[2] == match_key("KT&G", spell_letters=True)
    assert lines[2].split(",")[2] == "엘지화학"
