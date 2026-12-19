"""한국 법인 형태(주식회사, 유한회사 등)와 그 표기 변형 목록."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class LegalForm(Enum):
    """법인 형태. ``full`` 은 정식 명칭, ``abbr`` 은 괄호 약칭(없으면 ``None``)."""

    STOCK = ("주식회사", "(주)")
    LIMITED_COMPANY = ("유한회사", "(유)")
    LLC = ("유한책임회사", None)
    LIMITED_PARTNERSHIP = ("합자회사", "(합자)")
    GENERAL_PARTNERSHIP = ("합명회사", "(합명)")
    INCORPORATED_ASSOCIATION = ("사단법인", "(사)")
    FOUNDATION = ("재단법인", "(재)")
    SOCIAL_WELFARE = ("사회복지법인", None)
    SCHOOL = ("학교법인", None)
    MEDICAL = ("의료법인", None)
    AGRICULTURAL_COMPANY = ("농업회사법인", None)
    FARMING_ASSOCIATION = ("영농조합법인", None)
    FISHERY_COMPANY = ("어업회사법인", None)
    FISHERY_ASSOCIATION = ("영어조합법인", None)
    SOCIAL_COOPERATIVE = ("사회적협동조합", None)
    COOPERATIVE = ("협동조합", None)
    LAW_FIRM = ("법무법인", None)
    ACCOUNTING_FIRM = ("회계법인", None)
    TAX_FIRM = ("세무법인", None)
    PATENT_FIRM = ("특허법인", None)
    LABOR_FIRM = ("노무법인", None)
    CUSTOMS_FIRM = ("관세법인", None)
    LIMITED_MARK = ("(유한)", None)
    """'법무법인(유한)' 처럼 다른 형태 뒤에 붙는 유한 표시."""
    ENGLISH = ("영문 법인 표기", None)
    """Co., Ltd. / Inc. / Corp. 같은 영문 접미사."""

    def __init__(self, full: str, abbr: str | None) -> None:
        self.full = full
        self.abbr = abbr

    @property
    def is_korean(self) -> bool:
        """한국어 법인 형태이면 ``True`` (영문 접미사와 유한 표시는 제외)."""
        return self not in (LegalForm.ENGLISH, LegalForm.LIMITED_MARK)


class AliasKind(Enum):
    """표기 변형의 종류. 종류마다 이름에 붙을 수 있는 위치 규칙이 다르다."""

    PAREN = "paren"
    """'(주)' 처럼 괄호로 감싼 약칭. 앞뒤 어디든 붙여 써도 된다."""
    WORD = "word"
    """'주식회사' 처럼 정식 명칭."""
    ENGLISH = "english"
    """'Co., Ltd.' 같은 영문 접미사. 이름 뒤에만, 띄어 쓰거나 쉼표 뒤에 온다."""


@dataclass(frozen=True)
class Alias:
    """법인 형태 하나의 표기 변형."""

    text: str
    form: LegalForm
    kind: AliasKind
    glued_suffix_ok: bool = True
    """이름 뒤에 띄어쓰기 없이 붙은 경우도 법인 형태로 볼지 여부.

    '서울우유협동조합' 처럼 이름의 일부일 수 있는 형태는 ``False``.
    """


def _build_aliases() -> tuple[Alias, ...]:
    aliases: list[Alias] = []
    for form in LegalForm:
        if form in (LegalForm.ENGLISH, LegalForm.LIMITED_MARK):
            continue
        glued = form not in (LegalForm.COOPERATIVE, LegalForm.SOCIAL_COOPERATIVE)
        aliases.append(Alias(form.full, form, AliasKind.WORD, glued_suffix_ok=glued))
        if form.abbr:
            aliases.append(Alias(form.abbr, form, AliasKind.PAREN))

    extra_paren: dict[str, LegalForm] = {
        "(株)": LegalForm.STOCK,
        "(주식)": LegalForm.STOCK,
        "(사단)": LegalForm.INCORPORATED_ASSOCIATION,
        "(재단)": LegalForm.FOUNDATION,
        "(사복)": LegalForm.SOCIAL_WELFARE,
        "(유한)": LegalForm.LIMITED_MARK,
        "(유한책임)": LegalForm.LLC,
    }
    aliases.extend(Alias(text, form, AliasKind.PAREN) for text, form in extra_paren.items())

    english = (
        "co., ltd.",
        "co.,ltd.",
        "co., ltd",
        "co.,ltd",
        "co. ltd.",
        "co. ltd",
        "co ltd.",
        "co ltd",
        "co.ltd.",
        "co.ltd",
        "company limited",
        "company, limited",
        "corporation",
        "corp.",
        "corp",
        "incorporated",
        "inc.",
        "inc",
        "limited",
        "ltd.",
        "ltd",
        "l.l.c.",
        "llc",
        "co.",
    )
    aliases.extend(Alias(text, LegalForm.ENGLISH, AliasKind.ENGLISH) for text in english)

    # 긴 표기를 먼저 맞춰야 '사회적협동조합'이 '협동조합'으로, 'co., ltd.'가 'ltd.'로
    # 잘못 잘리지 않는다.
    return tuple(sorted(aliases, key=lambda a: len(a.text), reverse=True))


ALIASES: tuple[Alias, ...] = _build_aliases()
