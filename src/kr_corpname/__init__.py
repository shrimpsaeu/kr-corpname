"""한국 회사명 정규화와 매칭 도구.

㈜, (주), 주식회사, Co., Ltd. 처럼 제각각인 표기를 정리해
같은 회사를 같은 이름으로 다룰 수 있게 한다.
"""

from __future__ import annotations

__version__ = "0.2.0"

from .forms import LegalForm
from .keys import spell_letters
from .normalize import Style, group_by_key, is_same, match_key, normalize
from .parser import BRANCH_SUFFIXES, CorpName, Position, parse, prepare
from .synonyms import SynonymBook

__all__ = [
    "BRANCH_SUFFIXES",
    "CorpName",
    "LegalForm",
    "Position",
    "Style",
    "SynonymBook",
    "__version__",
    "group_by_key",
    "is_same",
    "match_key",
    "normalize",
    "parse",
    "prepare",
    "spell_letters",
]
