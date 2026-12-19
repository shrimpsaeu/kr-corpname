"""정규화된 표기 만들기, 매칭 키, 같은 회사 판별."""

from __future__ import annotations

from collections.abc import Iterable
from enum import Enum

from .forms import LegalForm
from .keys import name_key
from .parser import CorpName, parse
from .synonyms import SynonymBook


class Style(Enum):
    """:func:`normalize` 가 만드는 표기 방식."""

    PREFIX_ABBR = "prefix-abbr"
    """(주)삼성전자"""
    SUFFIX_ABBR = "suffix-abbr"
    """삼성전자(주)"""
    PREFIX_FULL = "prefix-full"
    """주식회사 삼성전자"""
    SUFFIX_FULL = "suffix-full"
    """삼성전자 주식회사"""
    BARE = "bare"
    """삼성전자"""


def _render_forms(forms: Iterable[LegalForm], *, abbr: bool) -> str:
    parts: list[str] = []
    for form in forms:
        if form is LegalForm.LIMITED_MARK:
            if parts:
                parts[-1] += form.full
            continue
        if abbr and form.abbr:
            parts.append(form.abbr)
        else:
            parts.append(form.full)
    return "".join(parts) if abbr and all(p.startswith("(") for p in parts) else " ".join(parts)


def normalize(
    text: str | CorpName,
    style: Style | str = Style.PREFIX_ABBR,
    *,
    keep_alias: bool = False,
    keep_branch: bool = True,
) -> str:
    """회사명을 한 가지 표기 방식으로 맞춘다.

    지점·사업장 표기는 ``keep_branch=False`` 가 아니면 맨 뒤에 붙여 둔다.

    >>> normalize("삼성전자 주식회사")
    '(주)삼성전자'
    >>> normalize("(주)삼성전자", Style.SUFFIX_FULL)
    '삼성전자 주식회사'
    >>> normalize("삼성전자(주) 수원사업장")
    '(주)삼성전자 수원사업장'
    """
    parsed = text if isinstance(text, CorpName) else parse(text)
    rendered = _render(parsed, Style(style), keep_alias=keep_alias)
    if keep_branch and parsed.branch:
        return f"{rendered} {parsed.branch}"
    return rendered


def _render(parsed: CorpName, style: Style, *, keep_alias: bool) -> str:
    body = parsed.name
    if keep_alias and parsed.alias:
        body = f"{body}({parsed.alias})"
    if style is Style.BARE:
        return body

    korean = [f for f in parsed.forms if f.is_korean or f is LegalForm.LIMITED_MARK]
    if not any(f.is_korean for f in korean):
        korean = []

    if parsed.english_suffix and not korean:
        return f"{body} {parsed.english_suffix}"
    if not korean:
        return body

    abbr = style in (Style.PREFIX_ABBR, Style.SUFFIX_ABBR)
    forms = _render_forms(korean, abbr=abbr)
    glue = "" if abbr and forms.startswith("(") else " "
    if style in (Style.PREFIX_ABBR, Style.PREFIX_FULL):
        return f"{forms}{glue}{body}"
    return f"{body}{glue}{forms}"


def match_key(
    text: str | CorpName,
    *,
    keep_form: bool = False,
    spell_letters: bool = False,
    synonyms: SynonymBook | None = None,
) -> str:
    """같은 회사를 찾을 때 쓰는 비교용 키를 만든다.

    법인 형태, 영문 별칭, 지점 표기, 공백, 문장부호를 모두 빼고 영문은 소문자로 바꾼다.

    - ``keep_form=True``: '사단법인 OO'과 '주식회사 OO'을 다른 키로 나눈다.
    - ``spell_letters=True``: 'LG' 같은 대문자 약자를 '엘지'로 읽어 '엘지화학'과 맞춘다.
    - ``synonyms``: :class:`SynonymBook` 에 적어 둔 별칭을 대표명으로 바꾼다.

    >>> match_key("㈜ 카카오") == match_key("카카오 주식회사 (Kakao Corp.)")
    True
    >>> match_key("LG화학", spell_letters=True) == match_key("엘지화학 주식회사")
    True
    """
    parsed = text if isinstance(text, CorpName) else parse(text)
    key = name_key(parsed.name, spell=spell_letters)
    if synonyms is not None and key:
        key = synonyms.resolve(key, spell=spell_letters)
    if keep_form and parsed.form is not None and key:
        return f"{parsed.form.full}:{key}"
    return key


def is_same(
    a: str | CorpName,
    b: str | CorpName,
    *,
    keep_form: bool = False,
    spell_letters: bool = False,
    synonyms: SynonymBook | None = None,
) -> bool:
    """두 회사명이 같은 회사를 가리키는 표기인지 비교한다(빈 키는 항상 다름).

    옵션은 :func:`match_key` 와 같다.
    """
    key_a = match_key(a, keep_form=keep_form, spell_letters=spell_letters, synonyms=synonyms)
    key_b = match_key(b, keep_form=keep_form, spell_letters=spell_letters, synonyms=synonyms)
    return bool(key_a) and key_a == key_b


def group_by_key(
    names: Iterable[str],
    *,
    keep_form: bool = False,
    spell_letters: bool = False,
    synonyms: SynonymBook | None = None,
) -> dict[str, list[str]]:
    """회사명들을 매칭 키별로 묶는다. 입력 순서를 지키고 빈 키는 건너뛴다.

    옵션은 :func:`match_key` 와 같다.
    """
    groups: dict[str, list[str]] = {}
    for name in names:
        key = match_key(name, keep_form=keep_form, spell_letters=spell_letters, synonyms=synonyms)
        if key:
            groups.setdefault(key, []).append(name)
    return groups
