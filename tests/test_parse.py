"""parse() 와 prepare() 테스트."""

from __future__ import annotations

import pytest

from kr_corpname import LegalForm, Position, parse, prepare


@pytest.mark.parametrize(
    ("raw", "name", "form", "position"),
    [
        ("㈜삼성전자", "삼성전자", LegalForm.STOCK, Position.PREFIX),
        ("㈜ 삼성전자", "삼성전자", LegalForm.STOCK, Position.PREFIX),
        ("(주)삼성전자", "삼성전자", LegalForm.STOCK, Position.PREFIX),
        ("( 주 ) 삼성전자", "삼성전자", LegalForm.STOCK, Position.PREFIX),
        ("（주）삼성전자", "삼성전자", LegalForm.STOCK, Position.PREFIX),
        ("주식회사 삼성전자", "삼성전자", LegalForm.STOCK, Position.PREFIX),
        ("주식회사삼성전자", "삼성전자", LegalForm.STOCK, Position.PREFIX),
        ("삼성전자(주)", "삼성전자", LegalForm.STOCK, Position.SUFFIX),
        ("삼성전자 ㈜", "삼성전자", LegalForm.STOCK, Position.SUFFIX),
        ("삼성전자 주식회사", "삼성전자", LegalForm.STOCK, Position.SUFFIX),
        ("삼성전자주식회사", "삼성전자", LegalForm.STOCK, Position.SUFFIX),
        ("(株)삼성전자", "삼성전자", LegalForm.STOCK, Position.PREFIX),
        (
            "(유)한국마이크로소프트",
            "한국마이크로소프트",
            LegalForm.LIMITED_COMPANY,
            Position.PREFIX,
        ),
        (
            "유한회사 한국마이크로소프트",
            "한국마이크로소프트",
            LegalForm.LIMITED_COMPANY,
            Position.PREFIX,
        ),
        ("OO 유한책임회사", "OO", LegalForm.LLC, Position.SUFFIX),
        (
            "㈔한국소프트웨어산업협회",
            "한국소프트웨어산업협회",
            LegalForm.INCORPORATED_ASSOCIATION,
            Position.PREFIX,
        ),
        ("재단법인 아름다운재단", "아름다운재단", LegalForm.FOUNDATION, Position.PREFIX),
        ("학교법인 연세대학교", "연세대학교", LegalForm.SCHOOL, Position.PREFIX),
        ("농업회사법인 OO", "OO", LegalForm.AGRICULTURAL_COMPANY, Position.PREFIX),
        ("사회적협동조합 OO", "OO", LegalForm.SOCIAL_COOPERATIVE, Position.PREFIX),
        ("법무법인 태평양", "태평양", LegalForm.LAW_FIRM, Position.PREFIX),
    ],
)
def test_korean_forms(raw: str, name: str, form: LegalForm, position: Position) -> None:
    parsed = parse(raw)
    assert parsed.name == name
    assert parsed.form is form
    assert parsed.position is position
    assert parsed.original == raw


def test_both_sides() -> None:
    parsed = parse("주식회사 OO(주)")
    assert parsed.name == "OO"
    assert parsed.position is Position.BOTH
    assert parsed.forms == (LegalForm.STOCK, LegalForm.STOCK)


def test_limited_mark_after_law_firm() -> None:
    parsed = parse("법무법인(유한) 태평양")
    assert parsed.name == "태평양"
    assert parsed.forms == (LegalForm.LAW_FIRM, LegalForm.LIMITED_MARK)
    assert parsed.form is LegalForm.LAW_FIRM


@pytest.mark.parametrize(
    "raw",
    ["유한양행", "주연테크", "사단장", "재단사", "서울우유협동조합", "합자"],
)
def test_names_that_only_look_like_forms_are_kept(raw: str) -> None:
    parsed = parse(raw)
    assert parsed.name == raw
    assert parsed.forms == ()
    assert parsed.position is Position.NONE


def test_form_only_input_is_not_emptied() -> None:
    assert parse("주식회사").name == "주식회사"
    assert parse("(주)").name == "(주)"


@pytest.mark.parametrize(
    ("raw", "name", "suffix"),
    [
        ("Samsung Electronics Co., Ltd.", "Samsung Electronics", "Co., Ltd."),
        ("Samsung Electronics Co.,Ltd", "Samsung Electronics", "Co.,Ltd"),
        ("Kakao Corp.", "Kakao", "Corp."),
        ("NAVER Corporation", "NAVER", "Corporation"),
        ("Coupang, Inc.", "Coupang", "Inc."),
        ("OO LLC", "OO", "LLC"),
    ],
)
def test_english_suffix(raw: str, name: str, suffix: str) -> None:
    parsed = parse(raw)
    assert parsed.name == name
    assert parsed.english_suffix == suffix
    assert parsed.form is None
    assert LegalForm.ENGLISH in parsed.forms


def test_english_suffix_needs_separator() -> None:
    # 'Inc' 로 끝나는 단어 자체는 자르지 않는다.
    assert parse("Zinc").name == "Zinc"
    assert parse("Cosmoltd").name == "Cosmoltd"


def test_trailing_english_alias() -> None:
    parsed = parse("카카오 주식회사 (Kakao Corp.)")
    assert parsed.name == "카카오"
    assert parsed.alias == "Kakao Corp."
    assert parsed.form is LegalForm.STOCK


def test_trailing_korean_paren_is_not_alias() -> None:
    parsed = parse("카카오(구 다음카카오)")
    assert parsed.alias is None
    assert parsed.name == "카카오(구 다음카카오)"


def test_prepare() -> None:
    assert prepare("  ㈜\u3000삼성  전자 ") == "(주) 삼성 전자"
    assert prepare("（ 주 ）ＬＧ") == "(주)LG"


def test_type_error() -> None:
    with pytest.raises(TypeError):
        parse(123)  # type: ignore[arg-type]
