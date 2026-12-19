"""v0.2 기능 테스트: 지점 분리, 약자 읽기, 별칭 사전."""

from __future__ import annotations

from pathlib import Path

import pytest

from kr_corpname import (
    LegalForm,
    Style,
    SynonymBook,
    group_by_key,
    is_same,
    match_key,
    normalize,
    parse,
    spell_letters,
)


@pytest.mark.parametrize(
    ("raw", "name", "branch"),
    [
        ("삼성전자 수원사업장", "삼성전자", "수원사업장"),
        ("(주)삼성전자 서울지점", "삼성전자", "서울지점"),
        ("삼성전자(주) 수원사업장", "삼성전자", "수원사업장"),
        ("삼성전자(수원사업장)", "삼성전자", "수원사업장"),
        ("주식회사 OO 본사", "OO", "본사"),
        ("농협은행 강남지점", "농협은행", "강남지점"),
        ("현대자동차 울산공장", "현대자동차", "울산공장"),
        ("OO 부산영업소", "OO", "부산영업소"),
    ],
)
def test_branch_split(raw: str, name: str, branch: str) -> None:
    parsed = parse(raw)
    assert parsed.name == name
    assert parsed.branch == branch


@pytest.mark.parametrize(
    "raw",
    ["서울지점", "(주)서울지점", "제일 공장", "OO 법률사무소", "한국연구소", "지점"],
)
def test_branch_not_split(raw: str) -> None:
    assert parse(raw).branch is None


def test_branch_split_can_be_turned_off() -> None:
    parsed = parse("(주)삼성전자 서울지점", split_branch=False)
    assert parsed.name == "삼성전자 서울지점"
    assert parsed.branch is None
    assert parsed.form is LegalForm.STOCK


def test_branch_shares_key_with_head_office() -> None:
    assert is_same("삼성전자 수원사업장", "㈜삼성전자")
    assert match_key("(주)삼성전자 서울지점") == "삼성전자"


def test_normalize_keeps_branch_by_default() -> None:
    raw = "삼성전자(주) 수원사업장"
    assert normalize(raw) == "(주)삼성전자 수원사업장"
    assert normalize(raw, Style.SUFFIX_FULL) == "삼성전자 주식회사 수원사업장"
    assert normalize(raw, keep_branch=False) == "(주)삼성전자"


@pytest.mark.parametrize(
    ("raw", "spelled"),
    [
        ("LG화학", "엘지화학"),
        ("SK하이닉스", "에스케이하이닉스"),
        ("CJ ENM", "씨제이 이엔엠"),
        ("KT", "케이티"),
        ("Samsung", "Samsung"),
        ("NAVER", "NAVER"),
        ("Kakao", "Kakao"),
        ("S-Oil", "에스-Oil"),
    ],
)
def test_spell_letters(raw: str, spelled: str) -> None:
    assert spell_letters(raw) == spelled


def test_spell_letters_in_keys() -> None:
    assert not is_same("LG화학", "엘지화학")
    assert is_same("LG화학", "엘지화학 주식회사", spell_letters=True)
    assert is_same("(주)KT", "케이티", spell_letters=True)
    assert is_same("NAVER", "Naver", spell_letters=True)


def test_synonym_book_basic() -> None:
    book = SynonymBook({"S-OIL": "에쓰오일", "케이티앤지": "KT&G"})
    assert len(book) == 2
    assert "S-OIL" in book
    assert "(주)S-OIL" in book
    assert "삼성전자" not in book
    assert 3 not in book
    assert book.resolve_name("(주)S-OIL") == "에쓰오일"
    assert book.resolve_name("삼성전자(주)") == "삼성전자"
    assert is_same("S-OIL", "에쓰오일(주)", synonyms=book)
    assert is_same("케이티앤지", "KT&G", synonyms=book)
    assert is_same("케이티앤지", "KT&G", synonyms=book, spell_letters=True)
    assert not is_same("S-OIL", "에쓰오일")


def test_synonym_book_chains_to_existing_canonical() -> None:
    book = SynonymBook()
    book.add("에스오일", "S-OIL")
    book.add("S-OIL", "에쓰오일")
    book.add("쌍용정유", "에스오일")
    # 나중에 'S-OIL' 이 '에쓰오일' 의 별칭이 되어도 앞서 넣은 별칭이 끝까지 이어진다.
    for name in ["에스오일", "S-OIL", "쌍용정유", "에쓰오일(주)"]:
        assert match_key(name, synonyms=book) == "에쓰오일"
    assert book.resolve_name("쌍용정유") == "에쓰오일"


def test_synonym_book_ignores_reverse_pair() -> None:
    book = SynonymBook({"현대차": "현대자동차"})
    book.add("현대자동차", "현대차")
    assert match_key("현대자동차", synonyms=book) == "현대자동차"
    assert match_key("현대차", synonyms=book) == "현대자동차"


def test_synonym_book_from_pairs_and_keep_form() -> None:
    book = SynonymBook([("현대차", "현대자동차")])
    assert match_key("현대차", synonyms=book, keep_form=True) == "현대자동차"
    assert match_key("(주)현대차", synonyms=book, keep_form=True) == "주식회사:현대자동차"
    groups = group_by_key(["현대차", "현대자동차(주)", "기아(주)"], synonyms=book)
    assert groups == {"현대자동차": ["현대차", "현대자동차(주)"], "기아": ["기아(주)"]}


def test_synonym_book_rejects_empty() -> None:
    with pytest.raises(ValueError):
        SynonymBook({"": "삼성전자"})


def test_synonym_book_from_csv(tmp_path: Path) -> None:
    path = tmp_path / "book.csv"
    path.write_bytes("별칭,대표명\nS-OIL,에쓰오일\n,빈칸\n현대차,현대자동차\n".encode("cp949"))
    book = SynonymBook.from_csv(path, encoding="cp949")
    assert len(book) == 2
    assert book.resolve_name("현대차") == "현대자동차"


def test_synonym_book_from_csv_custom_columns(tmp_path: Path) -> None:
    path = tmp_path / "book.csv"
    path.write_text("from,to\nS-OIL,에쓰오일\n", encoding="utf-8")
    book = SynonymBook.from_csv(path, variant_column="from", canonical_column="to")
    assert "S-OIL" in book
    with pytest.raises(ValueError, match="별칭"):
        SynonymBook.from_csv(path)
