"""회사명 문자열을 상호 본체, 법인 형태, 영문 별칭, 지점 표기로 나눈다."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from enum import Enum

from .forms import ALIASES, Alias, AliasKind, LegalForm

_SPACES = re.compile(r"\s+")
_PAREN_INNER_SPACES = re.compile(r"\(\s*([^()]*?)\s*\)")
_EDGE_JUNK = " ,·-/"
_HANGUL = re.compile(r"[가-힣ㄱ-ㅎㅏ-ㅣ]")
_TRAILING_PAREN = re.compile(r"^(?P<head>.*\S)\s*\((?P<inner>[^()]+)\)$")

BRANCH_SUFFIXES: tuple[str, ...] = (
    "지점",
    "지사",
    "분점",
    "본점",
    "본사",
    "영업소",
    "영업점",
    "출장소",
    "사업장",
    "사업소",
    "공장",
)
"""지점·사업장으로 보는 끝말. '서울지점'처럼 앞에 지역명 등이 붙은 낱말이어야 한다."""

_STANDALONE_BRANCH = ("본점", "본사")


class Position(Enum):
    """법인 형태가 이름의 어디에 붙어 있었는지."""

    NONE = "none"
    PREFIX = "prefix"
    SUFFIX = "suffix"
    BOTH = "both"


@dataclass(frozen=True)
class CorpName:
    """:func:`parse` 의 결과."""

    original: str
    """입력한 문자열 그대로."""
    name: str
    """법인 형태와 영문 별칭을 뗀 상호 본체. 예: '삼성전자'."""
    forms: tuple[LegalForm, ...] = field(default_factory=tuple)
    """찾은 법인 형태들(앞에 붙은 것부터 순서대로)."""
    position: Position = Position.NONE
    alias: str | None = None
    """이름 끝 괄호 안의 영문 표기. 예: '카카오(Kakao Corp.)' 의 'Kakao Corp.'."""
    english_suffix: str | None = None
    """'Co., Ltd.' 처럼 떼어 낸 영문 접미사(입력에 쓰인 모양 그대로)."""
    branch: str | None = None
    """'삼성전자 수원사업장' 의 '수원사업장' 처럼 떼어 낸 지점·사업장 표기."""

    @property
    def form(self) -> LegalForm | None:
        """대표 법인 형태. 한국어 형태가 있으면 그것을, 없으면 ``None``."""
        for form in self.forms:
            if form.is_korean:
                return form
        return None


def prepare(text: str) -> str:
    """비교하기 쉽도록 문자열을 다듬는다.

    NFKC 정규화로 '㈜'를 '(주)'로, 전각 괄호와 공백을 반각으로 바꾸고,
    연속된 공백을 하나로 줄이며, '( 주 )' 같은 괄호 안 공백을 없앤다.
    """
    result = unicodedata.normalize("NFKC", text)
    result = _SPACES.sub(" ", result).strip()
    return _PAREN_INNER_SPACES.sub(r"(\1)", result)


def _strip_edges(text: str) -> str:
    return text.strip(_EDGE_JUNK)


def _match_prefix(text: str, alias: Alias) -> str | None:
    if alias.kind is AliasKind.ENGLISH or not text.startswith(alias.text):
        return None
    rest = _strip_edges(text[len(alias.text) :])
    return rest or None


def _match_suffix(text: str, alias: Alias) -> str | None:
    if alias.kind is AliasKind.ENGLISH:
        if not text.casefold().endswith(alias.text):
            return None
        head = text[: len(text) - len(alias.text)]
        if not head or head[-1] not in " ,":
            return None
    else:
        if not text.endswith(alias.text):
            return None
        head = text[: len(text) - len(alias.text)]
        glued = bool(head) and head[-1] not in " ,)"
        if alias.kind is AliasKind.WORD and glued and not alias.glued_suffix_ok:
            return None
    rest = _strip_edges(head)
    return rest or None


def _strip_forms(
    text: str,
) -> tuple[str, list[LegalForm], list[LegalForm], str | None]:
    prefix_forms: list[LegalForm] = []
    suffix_forms: list[LegalForm] = []
    english: str | None = None
    changed = True
    while changed:
        changed = False
        for alias in ALIASES:
            rest = _match_prefix(text, alias)
            if rest is not None:
                prefix_forms.append(alias.form)
                text, changed = rest, True
                break
            before = text
            rest = _match_suffix(text, alias)
            if rest is not None:
                suffix_forms.insert(0, alias.form)
                if alias.kind is AliasKind.ENGLISH:
                    english = _strip_edges(before[len(before) - len(alias.text) :])
                text, changed = rest, True
                break
    return text, prefix_forms, suffix_forms, english


def _is_branch(token: str) -> bool:
    if token in _STANDALONE_BRANCH:
        return True
    return any(token.endswith(sfx) and len(token) > len(sfx) for sfx in BRANCH_SUFFIXES)


def _split_branch(text: str) -> tuple[str, str | None]:
    """끝에 붙은 지점·사업장 표기를 뗀다. 띄어 쓴 마지막 낱말이나 끝 괄호만 본다."""
    match = _TRAILING_PAREN.match(text)
    if match and _is_branch(match["inner"].strip()):
        return match["head"], match["inner"].strip()
    head, sep, last = text.rpartition(" ")
    if sep and head.strip(_EDGE_JUNK) and _is_branch(last):
        return head, last
    return text, None


def parse(text: str, *, split_branch: bool = True) -> CorpName:
    """회사명을 나눈다.

    ``split_branch=False`` 이면 '서울지점' 같은 끝말을 떼지 않고 이름에 남긴다.

    >>> p = parse("㈜ 삼성전자")
    >>> p.name, p.form
    ('삼성전자', <LegalForm.STOCK: ('주식회사', '(주)')>)
    >>> parse("삼성전자(주) 수원사업장").branch
    '수원사업장'
    """
    if not isinstance(text, str):
        raise TypeError(f"회사명은 문자열이어야 합니다: {type(text).__name__}")

    work = prepare(text)
    work, prefix_forms, suffix_forms, english = _strip_forms(work)

    alias: str | None = None
    match = _TRAILING_PAREN.match(work)
    if match and not _HANGUL.search(match["inner"]):
        alias = match["inner"].strip()
        work, more_prefix, more_suffix, more_english = _strip_forms(match["head"])
        prefix_forms += more_prefix
        suffix_forms = more_suffix + suffix_forms
        english = english or more_english

    branch: str | None = None
    if split_branch:
        head, branch = _split_branch(work)
        if branch is not None:
            work, more_prefix, more_suffix, more_english = _strip_forms(_strip_edges(head))
            prefix_forms += more_prefix
            suffix_forms = more_suffix + suffix_forms
            english = english or more_english

    if prefix_forms and suffix_forms:
        position = Position.BOTH
    elif prefix_forms:
        position = Position.PREFIX
    elif suffix_forms:
        position = Position.SUFFIX
    else:
        position = Position.NONE

    return CorpName(
        original=text,
        name=_strip_edges(work),
        forms=tuple(prefix_forms + suffix_forms),
        position=position,
        alias=alias,
        english_suffix=english,
        branch=branch,
    )
