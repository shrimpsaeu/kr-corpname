# kr-corpname

[![CI](https://github.com/shrimpsaeu/kr-corpname/actions/workflows/ci.yml/badge.svg)](https://github.com/shrimpsaeu/kr-corpname/actions/workflows/ci.yml)

`㈜삼성전자`, `(주) 삼성전자`, `삼성전자(주)`, `삼성전자 주식회사`, `주식회사삼성전자`…
같은 회사인데 표기가 제각각이라 엑셀 VLOOKUP, DB 조인, 거래처 중복 제거가 자꾸 어긋나죠.
**kr-corpname** 은 한국 회사명에서 법인 형태 표기를 떼어 내고, 한 가지 표기로 맞추고,
같은 회사인지 비교할 수 있는 키를 만들어 주는 작은 파이썬 라이브러리입니다.
`삼성전자 수원사업장` 같은 지점 표기, `LG화학`·`엘지화학` 같은 약자 읽기, 직접 만드는 별칭 사전도 지원합니다.

- 의존성 없음 (표준 라이브러리만 사용), Python 3.10 이상
- 타입 힌트 포함 (`py.typed`)
- 명령줄 도구 `kr-corpname` 와 CSV 일괄 처리 지원
- MIT 라이선스

## 설치

아직 PyPI에는 올리지 않았습니다. GitHub에서 바로 설치하세요(Git이 설치돼 있어야 합니다).

```bash
pip install "git+https://github.com/shrimpsaeu/kr-corpname.git@v0.2.0"
```

Git이 없다면 [릴리스 페이지](https://github.com/shrimpsaeu/kr-corpname/releases)에서 소스 zip을 받아 압축을 풀고, 그 폴더에서 `pip install .` 을 실행하세요.

처음 쓰는 분은 [사용 설명서](docs/사용설명서.md)부터 보세요. 설치부터 엑셀 거래처 목록 정리까지 순서대로 안내합니다.

## 빠른 시작

```python
from kr_corpname import parse, normalize, match_key, is_same, Style

p = parse("카카오 주식회사 (Kakao Corp.)")
p.name  # '카카오'
p.form  # LegalForm.STOCK  (p.form.full == '주식회사')
p.position  # Position.SUFFIX
p.alias  # 'Kakao Corp.'

normalize("삼성전자 주식회사")  # '(주)삼성전자'
normalize("㈜삼성전자", Style.SUFFIX_FULL)  # '삼성전자 주식회사'
normalize("( 주 )삼성전자", Style.BARE)  # '삼성전자'

match_key("(주) LG 화학")  # 'lg화학'
is_same("㈜ 카카오", "카카오 주식회사 (Kakao Corp.)")  # True
```

### 표기 방식 (`Style`)

| 값 | 결과 예 |
| --- | --- |
| `prefix-abbr` (기본) | `(주)삼성전자` |
| `suffix-abbr` | `삼성전자(주)` |
| `prefix-full` | `주식회사 삼성전자` |
| `suffix-full` | `삼성전자 주식회사` |
| `bare` | `삼성전자` |

약칭이 없는 형태(예: 학교법인)는 약칭 방식에서도 정식 명칭을 씁니다.

### 중복 묶기

```python
from kr_corpname import group_by_key

group_by_key(["㈜카카오", "네이버(주)", "카카오 주식회사", "주식회사 네이버"])
# {'카카오': ['㈜카카오', '카카오 주식회사'], '네이버': ['네이버(주)', '주식회사 네이버']}
```

`keep_form=True` 를 주면 `사단법인 OO` 과 `(주)OO` 처럼 법인 형태가 다른 이름을 다른 회사로 봅니다.

### 지점·사업장 표기 (v0.2)

이름 끝에 띄어 쓴 `서울지점`, `수원사업장`, `울산공장`, `본사` 같은 낱말이나 끝 괄호 `(수원사업장)` 은
`branch` 로 따로 뗍니다. 매칭 키에는 들어가지 않아 본사와 지점이 같은 키가 되고, `normalize()` 결과에는 맨 뒤에 다시 붙습니다.

```python
p = parse("삼성전자(주) 수원사업장")
p.name, p.branch  # ('삼성전자', '수원사업장')
normalize(p)  # '(주)삼성전자 수원사업장'
normalize(p, keep_branch=False)  # '(주)삼성전자'
is_same("삼성전자 수원사업장", "㈜삼성전자")  # True
parse("(주)삼성전자 서울지점", split_branch=False).name  # '삼성전자 서울지점'
```

알아보는 끝말: 지점, 지사, 분점, 본점, 본사, 영업소, 영업점, 출장소, 사업장, 사업소, 공장.
`본점`·`본사` 를 빼면 `서울지점` 처럼 앞에 다른 글자가 붙은 낱말만 지점으로 봅니다(`제일 공장` 은 그대로).

### 대문자 약자 읽기 (v0.2)

`spell_letters=True` 를 주면 `LG` → `엘지`, `SK` → `에스케이` 처럼 1~4글자 대문자 약자를 한국어 읽기로 바꿔 비교합니다.
`Samsung`, `NAVER` 처럼 소문자가 섞였거나 5글자 이상인 낱말은 바꾸지 않습니다.

```python
is_same("LG화학", "엘지화학 주식회사")  # False
is_same("LG화학", "엘지화학 주식회사", spell_letters=True)  # True
match_key("SK하이닉스(주)", spell_letters=True)  # '에스케이하이닉스'
```

### 별칭 사전 (v0.2)

`에쓰오일`·`S-OIL`, `케이티앤지`·`KT&G`, `현대차`·`현대자동차` 처럼 규칙으로는 못 맞추는 이름은
`SynonymBook` 에 직접 적어 둡니다. 회사명을 그대로 적어도 법인 형태와 공백은 알아서 빠집니다.

```python
from kr_corpname import SynonymBook

book = SynonymBook({"S-OIL": "에쓰오일", "현대차": "현대자동차"})
is_same("(주)S-OIL", "에쓰오일 주식회사", synonyms=book)  # True
book.resolve_name("현대차")  # '현대자동차'

# '별칭,대표명' 두 열이 있는 CSV 로도 만들 수 있습니다.
book = SynonymBook.from_csv("별칭사전.csv")  # 인코딩 기본값 utf-8-sig
```

별칭이 이어져 있으면(`쌍용정유` → `에스오일` → `S-OIL` → `에쓰오일`) 끝의 대표명까지 따라갑니다.
라이브러리 안에 실제 회사 별칭 목록을 넣어 두지는 않았습니다. 회사 이름은 바뀌기 쉬워서 쓰는 쪽에서 관리하는 편이 정확합니다.

### pandas 와 함께

```python
df["회사명_키"] = df["회사명"].map(match_key)
merged = left.merge(right, on="회사명_키")
```

## 명령줄 도구

```bash
kr-corpname parse "㈜삼성전자" "Kakao Corp."          # 한 줄에 하나씩 JSON
kr-corpname normalize --style suffix-full "삼성전자(주)"
kr-corpname key --keep-form "사단법인 OO"
kr-corpname key --spell-letters "LG화학"                # 엘지화학
kr-corpname key --synonyms 별칭사전.csv "(주)S-OIL"
cat 거래처.txt | kr-corpname key                       # 인자가 없으면 표준 입력을 읽음

# CSV의 '회사명' 열 옆에 회사명_정규화, 회사명_키, 회사명_법인형태, 회사명_지점 열을 붙여 저장
kr-corpname csv 거래처.csv --column 회사명 -o 결과.csv
kr-corpname csv 거래처.csv --column 회사명 --spell-letters --synonyms 별칭사전.csv -o 결과.csv
kr-corpname csv 옛날파일.csv --column 회사명 --encoding cp949 -o 결과.csv
```

모든 명령에 `--no-split-branch` 를 주면 지점 표기를 떼지 않습니다.

CSV 기본 인코딩은 엑셀에서 한글이 깨지지 않는 `utf-8-sig` 입니다.

## 알아보는 표기

| 법인 형태 | 알아보는 표기 |
| --- | --- |
| 주식회사 | `주식회사`, `(주)`, `㈜`, `（주）`, `( 주 )`, `(株)`, `(주식)` |
| 유한회사 | `유한회사`, `(유)` |
| 유한책임회사 | `유한책임회사`, `(유한책임)` |
| 합자회사 / 합명회사 | `합자회사`, `(합자)` / `합명회사`, `(합명)` |
| 사단법인 / 재단법인 | `사단법인`, `(사)`, `㈔`, `(사단)` / `재단법인`, `(재)`, `(재단)` |
| 기타 법인 | 사회복지법인(`(사복)`), 학교법인, 의료법인, 농업회사법인, 영농조합법인, 어업회사법인, 영어조합법인 |
| 협동조합 | 협동조합, 사회적협동조합 |
| 전문직 법인 | 법무법인, 회계법인, 세무법인, 특허법인, 노무법인, 관세법인, 그리고 뒤에 붙는 `(유한)` |
| 영문 접미사 | `Co., Ltd.`, `Co.,Ltd`, `Company Limited`, `Corp.`, `Corporation`, `Inc.`, `Ltd.`, `Limited`, `LLC` 등 |

이름 끝 괄호 안에 한글 없이 영문만 있으면(`카카오(Kakao Corp.)`) 영문 별칭(`alias`)으로 따로 뗍니다.

## 일부러 자르지 않는 경우

- `유한양행`, `주연테크`, `재단사` 처럼 법인 형태 글자로 **시작하지만 그 자체가 이름인** 경우는 그대로 둡니다.
  띄어쓰기 없이 붙은 정식 명칭(`주식회사삼성전자`)은 자르지만, 두 글자 줄임(`유한`, `주식`)은 괄호가 있어야 법인 형태로 봅니다.
- `서울우유협동조합` 처럼 이름 뒤에 **붙어 있는** `협동조합` 은 이름의 일부일 수 있어 자르지 않습니다. 띄어 쓴 `OO 협동조합` 은 자릅니다.
- `Zinc`, `Cosmoltd` 처럼 영문 접미사가 단어 안에 붙은 경우는 자르지 않습니다(앞에 공백이나 쉼표가 있어야 함).
- 입력이 `주식회사` 하나뿐이면 빈 문자열이 되지 않도록 그대로 둡니다.

### 지점 분리의 한계

- 지점 끝말은 낱말 끝만 보기 때문에 `OO 고기공장` 같은 가게 이름은 `OO` + `고기공장` 으로 잘릴 수 있습니다.
  이런 데이터라면 `split_branch=False` (명령줄은 `--no-split-branch`)를 쓰세요.
- `삼성전자서울지점` 처럼 띄어쓰기 없이 붙은 지점 표기는 떼지 않습니다.

## 하지 않는 것 (v0.2)

- `현대자동차` 와 `현대차`, `에쓰오일` 과 `S-OIL` 처럼 줄임말이나 고유한 영문 표기는 규칙으로 맞추지 않습니다. 별칭 사전에 적어 주세요.
- 대문자 약자 읽기는 글자 이름만 이어 붙입니다. `KT&G` 는 `케이티지` 가 되어 `케이티앤지` 와는 별칭 사전이 있어야 맞습니다.
- 사업자등록번호나 실제 등기 여부를 확인하지 않습니다. 이 도구는 문자열만 다룹니다.

## 개발

```bash
pip install -e ".[dev]"
pytest          # 단위 테스트와 문서 예제(doctest)
ruff check .
ruff format --check .
mypy src tests
```

## 라이선스

MIT
