"""상호 본체 문자열을 비교용 키로 바꾸는 저수준 함수."""

from __future__ import annotations

import re

LETTER_NAMES: dict[str, str] = {
    "A": "에이",
    "B": "비",
    "C": "씨",
    "D": "디",
    "E": "이",
    "F": "에프",
    "G": "지",
    "H": "에이치",
    "I": "아이",
    "J": "제이",
    "K": "케이",
    "L": "엘",
    "M": "엠",
    "N": "엔",
    "O": "오",
    "P": "피",
    "Q": "큐",
    "R": "알",
    "S": "에스",
    "T": "티",
    "U": "유",
    "V": "브이",
    "W": "더블유",
    "X": "엑스",
    "Y": "와이",
    "Z": "지",
}
"""영문 대문자를 한국어로 읽는 이름. 'LG' → '엘지'."""

_ACRONYM = re.compile(r"(?<![A-Za-z])[A-Z]{1,4}(?![A-Za-z])")


def spell_letters(text: str) -> str:
    """대문자 약자(1~4글자, 앞뒤에 다른 영문자 없음)를 한국어 읽기로 바꾼다.

    'Samsung', 'NAVER' 처럼 소문자가 섞였거나 5글자 이상인 낱말은 그대로 둔다.

    >>> spell_letters("LG화학")
    '엘지화학'
    >>> spell_letters("SK Hynix")
    '에스케이 Hynix'
    """
    return _ACRONYM.sub(lambda m: "".join(LETTER_NAMES[ch] for ch in m.group()), text)


def name_key(name: str, *, spell: bool = False) -> str:
    """상호 본체를 키로 바꾼다: (선택) 약자 읽기 → 소문자 → 글자·숫자만 남기기."""
    if spell:
        name = spell_letters(name)
    return "".join(ch for ch in name.casefold() if ch.isalnum())
