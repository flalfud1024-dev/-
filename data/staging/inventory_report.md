# 0단계 원자료 정리 보고 — inventory_report.md

작성: 2026-12-05 (자동 생성)

스크립트: code/stage0_organize/00_organize.py

입력 디렉토리: data/raw/

출력 디렉토리: data/staging/

## 1. 파일 목록

- `douban_comment_素食主义者_2013.xlsx` · 시트 `단평` · 451행
  - 열: comment_id, username, user_url, rating, date, location, content, votes, source
- `douban_comment_素食者_2016.xlsx` · 시트 `단평` · 537행
  - 열: comment_id, username, user_url, rating, date, location, content, votes, source
- `douban_comment_素食者_2021.xlsx` · 시트 `단평` · 1363행
  - 열: comment_id, username, user_url, rating, date, location, content, votes, source
- `douban_review_素食主义者_2013.xlsx` · 시트 `장평` · 2296행
  - 열: review_id, username, rating, date, title, publisher, useful, useless, replies, content, content_length
- `douban_review_素食者_2021.xlsx` · 시트 `장평` · 2296행
  - 열: review_id, username, rating, date, title, publisher, useful, useless, replies, content, content_length

### 제외된 시트

- `douban_comment_素食主义者_2013.xlsx` 의 두 번째 시트 `2021-20241009` (96행)
  - `단평` 시트의 **완전 부분집합** (comment_id 96/96 겹침) → 중복이므로 로드 제외

## 2. 판본 × 유형 분포 (중복 제거 후)

```
type             단평    장평
edition                  
2013            451    49
2016            537    88
2021           1363  2137
2023_reprint      0     6
other_lang_en     0    11
other_lang_ja     0     2
other_lang_ko     0     3
```

## 3. 날짜 범위 (판본·유형별)

```
                                   min                 max  count
edition       type                                               
2013          단평   2013-08-28 14:45:39 2026-02-10 08:45:13    451
              장평   2014-07-07 00:00:00 2025-07-28 00:00:00     49
2016          단평   2016-05-25 10:34:11 2026-02-18 18:42:01    537
              장평   2016-08-18 00:00:00 2026-01-20 00:00:00     88
2021          단평   2021-07-20 22:10:53 2026-02-18 20:22:30   1363
              장평   2021-08-12 00:00:00 2026-02-15 00:00:00   2137
2023_reprint  장평   2024-11-07 00:00:00 2025-07-07 00:00:00      6
other_lang_en 장평   2016-08-30 00:00:00 2025-03-29 00:00:00     11
other_lang_ja 장평   2018-11-17 00:00:00 2018-11-17 00:00:00      2
other_lang_ko 장평   2016-12-12 00:00:00 2023-10-25 00:00:00      3
```

- 날짜 변환 실패: **0건**

## 4. 중복과 충돌

- 원본 전체 행: 6943
- 중복 제거 후: 4647
- 제거된 중복 행: **2296건**

### 중복 그룹 통계 (같은 type+review_id가 여러 파일에 나타난 경우)

```
is_duplicate_group  False  True 
type                            
단평                   2351      0
장평                      1   4591
```

### edition 충돌 (같은 review_id가 서로 다른 판본으로 판정됨)

- 충돌 건수: **19건**

## 5. 미확인 행

- edition 미확인: **0건**

## 6. 외국어 판본 등 (분석 대상 외)

```
type           장평
edition          
2023_reprint    6
other_lang_en  11
other_lang_ja   2
other_lang_ko   3
```

- 외국어 판본과 2023 재판은 `raw_master.csv`에 보존되어 있다. 분석 단계에서 `edition in ['2013','2016','2021']` 조건으로 필터링한다.

## 7. 판본 판정 규칙 요약

### 단평

- 세 파일의 comment_id가 서로 겹치지 않음을 확인했으므로, **파일 이름의 판본**을 그대로 사용.

### 장평

- 두 파일(2013, 2021)의 review_id가 거의 완전 겹침(2295/2296). 같은 리뷰 pool로 보고, `publisher` 열로 판본 판정.
- `publisher`가 nan이면 **해당 파일의 판본 = 자기 판본**으로 간주 (사용자 전수 확인 결과: 2013 파일 nan 49건 = 2013중경판, 2021 파일 nan 2156건 = 2021사천판).
- `publisher`가 있으면 그 publisher의 판본:
  - `重庆*` → 2013, `四川*` → 2021, `漫遊*2016版` → 2016
- `漫遊者2023版`은 2016 재판이지만 분석 범위 밖(`2023_reprint`로 분류)
- `Hogarth`, `Granta`, `창비`, `cuon`은 외국어 판본으로 분류
- 그 외는 **미확인**

## 8. 출력 파일

- `data/staging/raw_master.csv` — 통일 스키마 전체 레코드
- `data/staging/column_mapping.csv` — 원본 열 → 통일 스키마 대응
- `data/staging/to_check.xlsx` — 미확인·충돌·날짜실패 행 (사용자 수동 확인 대상)
- `data/staging/inventory_report.md` — 본 보고서

## 9. 다음 단계 (사용자 확인 후)

- `to_check.xlsx`의 미확인·충돌 행을 사용자가 검토한 뒤 전처리 단계로 넘어간다.
- 전처리 단계부터 텍스트 정리, 날짜 필터, 분석 대상 필터링을 적용한다.


---

## 10. 사용자 판정 반영 (2026-12-05)

- 00_organize.py가 남긴 **edition 충돌 19건**에 대해 사용자가 **전부 2021**로 판정.
- 반영 스크립트: `code/stage0_organize/01_resolve_conflicts.py`
- 판정 로그: `data/staging/user_resolutions.csv`

### 반영 후 판본 × 유형 분포
```
type       단평    장평
edition            
2013      451    30
2016      537    88
2021     1363  2156
```

### 전체 (외국어 포함) 분포
```
type             단평    장평
edition                  
2013            451    30
2016            537    88
2021           1363  2156
2023_reprint      0     6
other_lang_en     0    11
other_lang_ja     0     2
other_lang_ko     0     3
```

- `to_check.xlsx` 는 비워졌다 (충돌 0건, 미확인 0건).
- 0단계는 완료되었다. 다음 단계는 전처리.
