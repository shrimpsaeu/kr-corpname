"""명령줄 도구 ``kr-corpname``."""

from __future__ import annotations

import argparse
import contextlib
import csv
import json
import sys
from collections.abc import Iterator, Sequence
from typing import TextIO

from . import __version__
from .normalize import Style, match_key, normalize
from .parser import CorpName, parse
from .synonyms import SynonymBook


def _names(args_names: Sequence[str], stdin: TextIO) -> Iterator[str]:
    if args_names:
        yield from args_names
        return
    for line in stdin:
        line = line.rstrip("\r\n")
        if line.strip():
            yield line


def _as_dict(parsed: CorpName) -> dict[str, object]:
    return {
        "original": parsed.original,
        "name": parsed.name,
        "form": parsed.form.full if parsed.form else None,
        "forms": [f.full for f in parsed.forms],
        "position": parsed.position.value,
        "alias": parsed.alias,
        "english_suffix": parsed.english_suffix,
        "branch": parsed.branch,
        "key": match_key(parsed),
    }


def _load_synonyms(ns: argparse.Namespace) -> SynonymBook | None:
    if not ns.synonyms:
        return None
    return SynonymBook.from_csv(ns.synonyms, encoding=ns.synonyms_encoding)


def _cmd_parse(ns: argparse.Namespace, out: TextIO) -> int:
    for name in _names(ns.names, sys.stdin):
        parsed = parse(name, split_branch=not ns.no_split_branch)
        out.write(json.dumps(_as_dict(parsed), ensure_ascii=False) + "\n")
    return 0


def _cmd_normalize(ns: argparse.Namespace, out: TextIO) -> int:
    for name in _names(ns.names, sys.stdin):
        parsed = parse(name, split_branch=not ns.no_split_branch)
        out.write(normalize(parsed, ns.style, keep_alias=ns.keep_alias) + "\n")
    return 0


def _cmd_key(ns: argparse.Namespace, out: TextIO) -> int:
    synonyms = _load_synonyms(ns)
    for name in _names(ns.names, sys.stdin):
        parsed = parse(name, split_branch=not ns.no_split_branch)
        key = match_key(
            parsed, keep_form=ns.keep_form, spell_letters=ns.spell_letters, synonyms=synonyms
        )
        out.write(key + "\n")
    return 0


def _cmd_csv(ns: argparse.Namespace, out: TextIO) -> int:
    with open(ns.path, encoding=ns.encoding, newline="") as src:
        reader = csv.DictReader(src)
        fields = list(reader.fieldnames or [])
        if ns.column not in fields:
            sys.stderr.write(f"열 '{ns.column}'이(가) 없습니다. 있는 열: {', '.join(fields)}\n")
            return 2
        synonyms = _load_synonyms(ns)
        added = [
            f"{ns.column}_정규화",
            f"{ns.column}_키",
            f"{ns.column}_법인형태",
            f"{ns.column}_지점",
        ]
        with contextlib.ExitStack() as stack:
            dest: TextIO = out
            if ns.output:
                dest = stack.enter_context(open(ns.output, "w", encoding=ns.encoding, newline=""))
            writer = csv.DictWriter(dest, fieldnames=fields + added)
            writer.writeheader()
            for row in reader:
                parsed = parse(row.get(ns.column) or "", split_branch=not ns.no_split_branch)
                row[added[0]] = normalize(parsed, ns.style)
                row[added[1]] = match_key(parsed, spell_letters=ns.spell_letters, synonyms=synonyms)
                row[added[2]] = parsed.form.full if parsed.form else ""
                row[added[3]] = parsed.branch or ""
                writer.writerow(row)
    return 0


def _add_branch_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--no-split-branch",
        action="store_true",
        help="'서울지점' 같은 지점·사업장 표기를 떼지 않고 이름에 남김",
    )


def _add_key_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--spell-letters", action="store_true", help="LG→엘지처럼 대문자 약자를 한국어로 읽어 비교"
    )
    parser.add_argument("--synonyms", help="'별칭,대표명' 열이 있는 별칭 사전 CSV")
    parser.add_argument("--synonyms-encoding", default="utf-8-sig", help="별칭 사전 CSV 인코딩")


def build_parser() -> argparse.ArgumentParser:
    """명령줄 인자 해석기를 만든다."""
    styles = [s.value for s in Style]
    parser = argparse.ArgumentParser(
        prog="kr-corpname",
        description="㈜, 주식회사, (주) 같은 표기가 섞인 한국 회사명을 정리합니다.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_parse = sub.add_parser("parse", help="회사명을 나눠 JSON 줄로 출력")
    p_parse.add_argument("names", nargs="*", help="회사명(없으면 표준 입력에서 한 줄씩)")
    _add_branch_option(p_parse)
    p_parse.set_defaults(func=_cmd_parse)

    p_norm = sub.add_parser("normalize", help="한 가지 표기 방식으로 맞추기")
    p_norm.add_argument("names", nargs="*")
    p_norm.add_argument("--style", choices=styles, default=Style.PREFIX_ABBR.value)
    p_norm.add_argument("--keep-alias", action="store_true", help="영문 별칭 괄호를 남김")
    _add_branch_option(p_norm)
    p_norm.set_defaults(func=_cmd_normalize)

    p_key = sub.add_parser("key", help="비교용 매칭 키 출력")
    p_key.add_argument("names", nargs="*")
    p_key.add_argument("--keep-form", action="store_true", help="법인 형태를 키에 포함")
    _add_branch_option(p_key)
    _add_key_options(p_key)
    p_key.set_defaults(func=_cmd_key)

    p_csv = sub.add_parser("csv", help="CSV의 회사명 열 옆에 정규화·키·법인형태 열 추가")
    p_csv.add_argument("path")
    p_csv.add_argument("--column", required=True, help="회사명이 든 열 이름")
    p_csv.add_argument("--output", "-o", help="저장할 파일(없으면 화면에 출력)")
    p_csv.add_argument(
        "--encoding", default="utf-8-sig", help="입출력 인코딩(기본 utf-8-sig, 엑셀용)"
    )
    p_csv.add_argument("--style", choices=styles, default=Style.PREFIX_ABBR.value)
    _add_branch_option(p_csv)
    _add_key_options(p_csv)
    p_csv.set_defaults(func=_cmd_csv)
    return parser


def main(argv: Sequence[str] | None = None, out: TextIO | None = None) -> int:
    """명령줄 진입점. 종료 코드를 돌려준다."""
    ns = build_parser().parse_args(argv)
    result: int = ns.func(ns, out or sys.stdout)
    return result


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
