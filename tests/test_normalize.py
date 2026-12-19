"""normalize(), match_key(), is_same(), group_by_key() 테스트."""

from __future__ import annotations

import pytest

from kr_corpname import Style, group_by_key, is_same, match_key, normalize, parse

VARIANTS = [
    "㈜삼성전자",
    "(주) 삼성전자",
    "삼성전자(주)",
    "삼성전자 주식회사",
    "주식회사삼성전자",
    "（주）삼성전자",
]


@pytest.mark.parametrize("raw", VARIANTS)
@pytest.mark.parametrize(
    ("style", "expected"),
    [
        (Style.PREFIX_ABBR, "(주)삼성전자"),
        (Style.SUFFIX_ABBR, "삼성전자(주)"),
        (Style.PREFIX_FULL, "주식회사 삼성전자"),
        (Style.SUFFIX_FULL, "삼성전자 주식회사"),
        (Style.BARE, "삼성전자"),
    ],
)
def test_normalize_styles(raw: str, style: Style, expected: str) -> None:
    assert normalize(raw, style) == expected


def test_style_accepts_string() -> None:
    assert normalize("삼성전자(주)", "prefix-full") == "주식회사 삼성전자"
    with pytest.raises(ValueError):
        normalize("삼성전자(주)", "nope")


def test_form_without_abbr_uses_full_name() -> None:
    assert normalize("학교법인 연세대학교", Style.PREFIX_ABBR) == "학교법인 연세대학교"
    assert normalize("연세대학교 학교법인", Style.SUFFIX_ABBR) == "연세대학교 학교법인"


def test_limited_mark_rendering() -> None:
    assert normalize("법무법인(유한) 태평양", Style.PREFIX_FULL) == "법무법인(유한) 태평양"
    assert normalize("법무법인(유한) 태평양", Style.SUFFIX_FULL) == "태평양 법무법인(유한)"


def test_no_form_returns_name() -> None:
    assert normalize("유한양행") == "유한양행"


def test_english_suffix_is_kept_unless_bare() -> None:
    assert normalize("Kakao  Corp.") == "Kakao Corp."
    assert normalize("Kakao Corp.", Style.BARE) == "Kakao"


def test_keep_alias() -> None:
    raw = "카카오 주식회사 (Kakao Corp.)"
    assert normalize(raw) == "(주)카카오"
    assert normalize(raw, keep_alias=True) == "(주)카카오(Kakao Corp.)"


def test_normalize_accepts_parsed() -> None:
    assert normalize(parse("삼성전자 ㈜")) == "(주)삼성전자"


def test_match_key_is_shared_by_variants() -> None:
    keys = {match_key(v) for v in VARIANTS}
    assert keys == {"삼성전자"}


def test_match_key_drops_space_punctuation_and_case() -> None:
    assert match_key("(주) LG 화학") == match_key("LG화학 주식회사") == "lg화학"
    assert match_key("S-Oil ㈜") == "soil"
    assert match_key("Samsung Electronics Co., Ltd.") == "samsungelectronics"


def test_match_key_keep_form() -> None:
    assert match_key("사단법인 OO", keep_form=True) == "사단법인:oo"
    assert match_key("(주)OO", keep_form=True) == "주식회사:oo"
    assert match_key("OO", keep_form=True) == "oo"


def test_is_same() -> None:
    assert is_same("㈜ 카카오", "카카오 주식회사 (Kakao Corp.)")
    assert not is_same("(주)카카오", "(주)카카오뱅크")
    assert not is_same("사단법인 OO", "(주)OO", keep_form=True)
    assert is_same("사단법인 OO", "(주)OO")
    assert not is_same("", "")
    assert not is_same("---", "...")


def test_group_by_key() -> None:
    names = ["㈜카카오", "네이버(주)", "카카오 주식회사", "", "NAVER Corp.", "주식회사 네이버"]
    groups = group_by_key(names)
    assert groups == {
        "카카오": ["㈜카카오", "카카오 주식회사"],
        "네이버": ["네이버(주)", "주식회사 네이버"],
        "naver": ["NAVER Corp."],
    }
