"""
0단계 보조: edition 충돌 사용자 판정 반영

00_organize.py가 자동 판정에서 edition 충돌로 남긴 19건을
사용자 판정(전부 2021)으로 확정한다.

입력: data/staging/raw_master.csv, data/staging/to_check.xlsx
출력: data/staging/raw_master.csv (갱신), data/staging/to_check.xlsx (공란),
      data/staging/inventory_report.md (추가 섹션)
      data/staging/user_resolutions.csv (판정 로그)
"""
import pandas as pd
from pathlib import Path
from datetime import datetime

STAGING = Path("/home/user/-/data/staging")

# ─── 1. 충돌 목록 로드 ────────────────────────────────────────────────────
to_check = pd.read_excel(STAGING/'to_check.xlsx')
conflict_rows = to_check[to_check['reason']=='edition_conflict'].copy()
assert len(conflict_rows) == 19, f"예상 19건, 실제 {len(conflict_rows)}건"

# ─── 2. 사용자 판정: 전부 2021 ────────────────────────────────────────────
USER_DECISION = '2021'

# ─── 3. raw_master에 반영 ─────────────────────────────────────────────────
master = pd.read_csv(STAGING/'raw_master.csv')
master['review_id'] = master['review_id'].astype(str)
conflict_rows['review_id'] = conflict_rows['review_id'].astype(str)

resolve_log = []
for _, c in conflict_rows.iterrows():
    rid = str(c['review_id'])
    # 해당 리뷰 찾기 (장평이어야 함)
    mask = (master['review_id']==rid) & (master['type']=='장평')
    hits = master[mask]
    if len(hits) == 0:
        resolve_log.append({'review_id': rid, 'status': 'not_found'})
        continue
    old_edition = hits.iloc[0]['edition']
    old_basis = hits.iloc[0]['edition_basis']
    master.loc[mask, 'edition'] = USER_DECISION
    master.loc[mask, 'edition_basis'] = f"user_resolved: conflict({c['editions_found']}) → {USER_DECISION}"
    resolve_log.append({
        'review_id': rid,
        'status': 'resolved',
        'old_edition': old_edition,
        'new_edition': USER_DECISION,
        'editions_found': c['editions_found'],
        'old_basis': old_basis,
        'url': c.get('url',''),
        'text_preview': c.get('text_preview',''),
    })

# ─── 4. 저장 ──────────────────────────────────────────────────────────────
master.to_csv(STAGING/'raw_master.csv', index=False)

# user_resolutions.csv (판정 로그 보관)
pd.DataFrame(resolve_log).to_csv(STAGING/'user_resolutions.csv', index=False)

# to_check.xlsx: edition_conflict 제거, 다른 사유는 유지
others = to_check[to_check['reason']!='edition_conflict']
if len(others) == 0:
    # 공란 양식 유지
    pd.DataFrame(columns=['reason','review_id','type','url','source_file',
                           'source_row','text_preview']).to_excel(
        STAGING/'to_check.xlsx', index=False)
else:
    others.to_excel(STAGING/'to_check.xlsx', index=False)

# ─── 5. inventory_report.md에 섹션 추가 ───────────────────────────────────
report_path = STAGING/'inventory_report.md'
with open(report_path, 'r', encoding='utf-8') as f:
    report = f.read()

addition = f"""

---

## 10. 사용자 판정 반영 (2026-12-05)

- 00_organize.py가 남긴 **edition 충돌 19건**에 대해 사용자가 **전부 2021**로 판정.
- 반영 스크립트: `code/stage0_organize/01_resolve_conflicts.py`
- 판정 로그: `data/staging/user_resolutions.csv`

### 반영 후 판본 × 유형 분포
```
{master[master['edition'].isin(['2013','2016','2021'])].pivot_table(
    index='edition', columns='type', values='review_id', aggfunc='count', fill_value=0).to_string()}
```

### 전체 (외국어 포함) 분포
```
{master.pivot_table(index='edition', columns='type', values='review_id',
                     aggfunc='count', fill_value=0).to_string()}
```

- `to_check.xlsx` 는 비워졌다 (충돌 0건, 미확인 0건).
- 0단계는 완료되었다. 다음 단계는 전처리.
"""
with open(report_path, 'w', encoding='utf-8') as f:
    f.write(report + addition)

# ─── 6. 콘솔 요약 ─────────────────────────────────────────────────────────
print("="*78)
print(" edition 충돌 사용자 판정 반영 완료")
print("="*78)
print(f"\n사용자 판정: 전부 → {USER_DECISION}")
print(f"반영된 리뷰: {len([r for r in resolve_log if r['status']=='resolved'])} / 19")
print(f"\n반영 후 판본 × 유형 (분석 대상 3판본만):")
analysis = master[master['edition'].isin(['2013','2016','2021'])]
print(analysis.pivot_table(index='edition', columns='type',
                             values='review_id', aggfunc='count', fill_value=0).to_string())
print(f"\n산출물:")
print(f"  - data/staging/raw_master.csv (갱신)")
print(f"  - data/staging/to_check.xlsx (공란)")
print(f"  - data/staging/user_resolutions.csv (판정 로그)")
print(f"  - data/staging/inventory_report.md (섹션 10 추가)")
print(f"\n0단계 완료. 다음 단계는 전처리.")
