"""'에쓰오일'과 'S-OIL' 처럼 규칙으로는 못 맞추는 이름을 사용자가 묶어 두는 사전."""

from __future__ import annotations

import csv
import os
from collections.abc import Iterable, Mapping

from .keys import name_key
from .parser import parse


def _base(name: str, *, spell: bool) -> str:
    return name_key(parse(name).name, spell=spell)


class SynonymBook:
    """별칭 → 대표명 사전. :func:`kr_corpname.match_key` 의 ``synonyms`` 로 넘겨 쓴다.

    별칭과 대표명은 회사명 그대로 적어도 된다. 법인 형태, 공백, 대소문자는 키를 만들 때
    알아서 빠진다.

    >>> book = SynonymBook({"S-OIL": "에쓰오일", "케이티앤지": "KT&G"})
    >>> book.resolve_name("(주)S-OIL")
    '에쓰오일'
    """

    def __init__(self, pairs: Mapping[str, str] | Iterable[tuple[str, str]] | None = None) -> None:
        # 약자 읽기를 켰을 때와 껐을 때의 키를 따로 보관한다.
        self._maps: dict[bool, dict[str, str]] = {False: {}, True: {}}
        self._canonical_names: dict[str, str] = {}
        if pairs is None:
            return
        items = pairs.items() if isinstance(pairs, Mapping) else pairs
        for variant, canonical in items:
            self.add(variant, canonical)

    def add(self, variant: str, canonical: str) -> None:
        """별칭 하나를 대표명에 묶는다.

        대표명이 이미 다른 이름의 별칭이면 그 끝의 대표명으로 잇는다. 이미 반대 방향으로
        묶여 있는 쌍(대표명이 이 별칭을 가리키는 경우)은 순환을 막기 위해 무시한다.
        """
        for spell, mapping in self._maps.items():
            variant_key = _base(variant, spell=spell)
            canonical_key = _base(canonical, spell=spell)
            if not variant_key or not canonical_key:
                raise ValueError(f"빈 이름은 사전에 넣을 수 없습니다: {variant!r} → {canonical!r}")
            root = self.resolve(canonical_key, spell=spell)
            if root == self.resolve(variant_key, spell=spell):
                continue
            mapping[variant_key] = root
            mapping.setdefault(root, root)
            if not spell:
                self._canonical_names.setdefault(root, parse(canonical).name)

    def resolve(self, key: str, *, spell: bool = False) -> str:
        """키를 대표명의 키로 바꾼다. 별칭이 이어져 있으면 끝까지 따라간다.

        사전에 없으면 그대로 돌려준다.
        """
        mapping = self._maps[spell]
        seen: set[str] = set()
        while key in mapping and mapping[key] != key and key not in seen:
            seen.add(key)
            key = mapping[key]
        return key

    def resolve_name(self, name: str) -> str:
        """회사명에 해당하는 대표명을 돌려준다. 사전에 없으면 상호 본체를 돌려준다."""
        parsed_name = parse(name).name
        key = self.resolve(name_key(parsed_name))
        return self._canonical_names.get(key, parsed_name)

    def __len__(self) -> int:
        return sum(1 for k, v in self._maps[False].items() if k != v)

    def __contains__(self, name: object) -> bool:
        return isinstance(name, str) and _base(name, spell=False) in self._maps[False]

    @classmethod
    def from_csv(
        cls,
        path: str | os.PathLike[str],
        *,
        variant_column: str = "별칭",
        canonical_column: str = "대표명",
        encoding: str = "utf-8-sig",
    ) -> SynonymBook:
        """'별칭,대표명' 열이 있는 CSV 파일로 사전을 만든다. 빈 칸이 있는 줄은 건너뛴다."""
        book = cls()
        with open(path, encoding=encoding, newline="") as src:
            reader = csv.DictReader(src)
            missing = {variant_column, canonical_column} - set(reader.fieldnames or [])
            if missing:
                raise ValueError(f"CSV에 열이 없습니다: {', '.join(sorted(missing))}")
            for row in reader:
                variant = (row.get(variant_column) or "").strip()
                canonical = (row.get(canonical_column) or "").strip()
                if variant and canonical:
                    book.add(variant, canonical)
        return book
