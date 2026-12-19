# 변경 기록

## 0.2.0 (2026-12-19)

- 지점·사업장 표기 분리: `CorpName.branch`, `parse(split_branch=...)`, `normalize(keep_branch=...)`.
  끝말 11가지(지점, 지사, 분점, 본점, 본사, 영업소, 영업점, 출장소, 사업장, 사업소, 공장)와 끝 괄호를 지원.
- 대문자 약자 읽기: `spell_letters()`, `match_key(spell_letters=True)` (LG → 엘지).
- 별칭 사전 `SynonymBook`: 딕셔너리, 쌍 목록, CSV(`from_csv`)로 만들고 별칭 사슬을 끝까지 따라감.
- `match_key`, `is_same`, `group_by_key` 에 `spell_letters`, `synonyms` 옵션 추가.
- 명령줄: `--no-split-branch`, `--spell-letters`, `--synonyms`, `--synonyms-encoding` 추가, `parse` 결과에 `branch`, `csv` 결과에 `_지점` 열 추가.

## 0.1.0 (2026-12-19)

- 첫 버전.
- `parse()`: 상호 본체, 법인 형태(앞/뒤/양쪽), 영문 접미사, 영문 별칭 분리.
- `normalize()`: 5가지 표기 방식(`prefix-abbr`, `suffix-abbr`, `prefix-full`, `suffix-full`, `bare`).
- `match_key()`, `is_same()`, `group_by_key()`: 같은 회사 비교와 묶기.
- 명령줄 도구 `kr-corpname` (`parse`, `normalize`, `key`, `csv`).
