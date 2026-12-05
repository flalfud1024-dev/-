"""
0단계: 원자료 정리 (전처리 이전)

목표: 세 판본(2013 素食主义者, 2016 素食者 타이완판, 2021 素食者)의
더우반 단평과 장평이 섞인 원본 파일들을 하나의 통일 스키마로 통합한다.

원칙:
- 원본 파일(raw/)은 수정하지 않는다. 작업은 staging/에서.
- 텍스트 정리, 날짜 필터, 임의 삭제는 이 단계에서 하지 않는다.
- 자동으로 판정할 수 없는 행은 '미확인'으로 남겨 to_check.xlsx로 보고.

통일 스키마:
  review_id, edition, type, title, text_raw, user_name, user_id,
  date, date_raw, rating, useful_count, url,
  source_file, source_sheet, source_row,
  edition_basis, type_basis, dup_info
"""
import pandas as pd
import re
from pathlib import Path

RAW = Path("/home/user/-/data/raw")
STAGING = Path("/home/user/-/data/staging")
STAGING.mkdir(parents=True, exist_ok=True)

# ─── 파일 메타 ────────────────────────────────────────────────────────────
# (파일명, 파일 이름이 가리키는 edition, 유형, 사용할 시트)
FILES = [
    ('douban_comment_素食主义者_2013.xlsx', '2013', '단평', '단평'),
    ('douban_comment_素食者_2016.xlsx',    '2016', '단평', '단평'),
    ('douban_comment_素食者_2021.xlsx',    '2021', '단평', '단평'),
    ('douban_review_素食主义者_2013.xlsx',  '2013', '장평', '장평'),
    ('douban_review_素食者_2021.xlsx',     '2021', '장평', '장평'),
]

# ─── 판본 판정 규칙 (장평: publisher 기준) ─────────────────────────────────
def judge_edition_review(publisher, file_edition):
    """장평: publisher로 판본 판정. publisher nan이면 파일 이름 기준."""
    if pd.isna(publisher) or str(publisher).strip() == '':
        return file_edition, f'publisher_nan → file={file_edition} (self edition)'
    pub = str(publisher)
    if '重庆' in pub:
        return '2013', f'publisher={pub}'
    if '四川' in pub:
        return '2021', f'publisher={pub}'
    if '漫遊' in pub and '2016' in pub:
        return '2016', f'publisher={pub}'
    if '漫遊' in pub and '2023' in pub:
        return '2023_reprint', f'publisher={pub} (2016 재판, 분석 외)'
    if 'Hogarth' in pub:
        return 'other_lang_en', f'publisher={pub}'
    if 'Granta' in pub:
        return 'other_lang_en', f'publisher={pub}'
    if '창비' in pub:
        return 'other_lang_ko', f'publisher={pub}'
    if 'cuon' in pub.lower():
        return 'other_lang_ja', f'publisher={pub}'
    return '미확인', f'publisher={pub} (인식 안 됨)'

def judge_edition_comment(file_edition):
    """단평: 파일 이름만 사용 (단평 ID 세 파일 간 겹침 0건 확인됨)."""
    return file_edition, f'file_name={file_edition} (comment files no overlap)'

def judge_type(file_name):
    if '_comment_' in file_name: return '단평', 'file_name contains _comment_'
    if '_review_'  in file_name: return '장평', 'file_name contains _review_'
    return '미확인', 'file_name pattern not recognized'

# ─── 유틸 ──────────────────────────────────────────────────────────────────
def extract_user_id(url):
    if pd.isna(url): return ''
    m = re.search(r'people/([^/]+)/?', str(url))
    return m.group(1) if m else ''

def build_review_url(rid):
    if pd.isna(rid): return ''
    try:
        rid_int = int(rid)
    except Exception:
        return ''
    return f'https://book.douban.com/review/{rid_int}/'

# ─── 1. 모든 행을 통일 스키마로 로드 (중복 제거 전) ────────────────────────
records = []
file_summary = []

for fname, file_ed, file_type, sheet in FILES:
    fpath = RAW / fname
    df = pd.read_excel(fpath, sheet_name=sheet)
    file_summary.append({
        'file': fname,
        'sheet': sheet,
        'rows': len(df),
        'columns': ', '.join(df.columns),
    })
    for idx, row in df.iterrows():
        if file_type == '단평':
            ed, ed_basis = judge_edition_comment(file_ed)
            rid = row['comment_id']
            url = ''
            text = row.get('content', '')
            un = row.get('username', '')
            uid = extract_user_id(row.get('user_url', ''))
            date_raw = row.get('date', '')
            rating = row.get('rating')
            useful = row.get('votes')
            title = ''
        else:  # 장평
            ed, ed_basis = judge_edition_review(row.get('publisher'), file_ed)
            rid = row['review_id']
            url = build_review_url(rid)
            text = row.get('content', '')
            un = row.get('username', '')
            uid = ''  # 장평에는 user_url 열 없음
            date_raw = row.get('date', '')
            rating = row.get('rating')
            useful = row.get('useful')
            title = row.get('title', '')

        ty, ty_basis = judge_type(fname)
        records.append({
            'review_id': rid,
            'edition': ed,
            'type': ty,
            'title': title if pd.notna(title) else '',
            'text_raw': text if pd.notna(text) else '',
            'user_name': un if pd.notna(un) else '',
            'user_id': uid,
            'date_raw': str(date_raw) if pd.notna(date_raw) else '',
            'rating': rating if pd.notna(rating) else None,
            'useful_count': int(useful) if pd.notna(useful) else None,
            'url': url,
            'source_file': fname,
            'source_sheet': sheet,
            'source_row': idx,
            'edition_basis': ed_basis,
            'type_basis': ty_basis,
        })

master_raw = pd.DataFrame(records)

# 2013 단평 파일의 '2021-20241009' 시트는 '단평' 시트의 부분집합(확인됨)이므로
# 애초에 로드하지 않았다. 보고서에 기록.

# ─── 2. 날짜 변환 ─────────────────────────────────────────────────────────
# 'YYYY-MM-DD'와 'YYYY-MM-DD HH:MM:SS'가 섞여 있어 format='mixed' 필요
master_raw['date'] = pd.to_datetime(
    master_raw['date_raw'].astype(str).str.strip(),
    errors='coerce', format='mixed')
n_date_fail = (master_raw['date'].isna() & master_raw['date_raw'].ne('')).sum()

# ─── 3. 중복 확인 (삭제 전 보고) ───────────────────────────────────────────
# 장평은 두 파일에 같은 review_id가 있음. 단평은 세 파일 간 겹침 0건.
# 같은 (type, review_id) 중복 그룹 식별.
master_raw['dup_group_key'] = master_raw['type'] + '|' + master_raw['review_id'].astype(str)
dup_counts = master_raw.groupby('dup_group_key').size()
dup_keys = set(dup_counts[dup_counts > 1].index)
master_raw['is_duplicate_group'] = master_raw['dup_group_key'].isin(dup_keys)

# 중복 그룹 내 edition 충돌 확인
conflicts = []
for key in dup_keys:
    group = master_raw[master_raw['dup_group_key']==key]
    unique_eds = group['edition'].unique()
    if len(unique_eds) > 1:
        conflicts.append({
            'review_id': group['review_id'].iloc[0],
            'type': group['type'].iloc[0],
            'editions_found': list(unique_eds),
            'source_files': list(group['source_file']),
            'edition_bases': list(group['edition_basis']),
            'text_preview': str(group['text_raw'].iloc[0])[:120],
            'url': group['url'].iloc[0] if group['url'].iloc[0] else '',
        })

# ─── 4. 중복 제거 (한 번만 유지) ────────────────────────────────────────────
# 규칙: 같은 (type, review_id) 그룹 안에서
#   1) edition이 모두 같으면: edition이 파일 이름의 편집본과 "일치"하는 행 우선,
#      일치가 없으면 첫 번째 행 유지.
#   2) edition이 다르면: 충돌로 분류되어 to_check에 보고. 여기서는 임시로 첫 번째 행 유지.
def dedup_priority(group):
    # 파일 이름의 edition 추출
    def file_edition(fname):
        for fe in ('2013','2016','2021'):
            if fe in fname: return fe
        return ''
    group = group.copy()
    group['file_ed'] = group['source_file'].apply(file_edition)
    group['ed_file_match'] = (group['edition'] == group['file_ed']).astype(int)
    # 우선순위: 1) edition이 파일 이름 edition과 일치, 2) publisher가 nan(자기 판본), 3) 처음 등장
    group = group.sort_values(['ed_file_match','source_row'], ascending=[False, True])
    return group.iloc[0]

# 중복 그룹 크기 정보를 미리 붙여둠
master_raw['dup_group_size'] = master_raw['dup_group_key'].map(dup_counts)

master_dedup = (master_raw
                .groupby('dup_group_key', group_keys=False)
                .apply(dedup_priority, include_groups=False)
                .reset_index(drop=True))

n_removed = len(master_raw) - len(master_dedup)

# ─── 5. 출력 ───────────────────────────────────────────────────────────────
cols_out = [
    'review_id','edition','type','title','text_raw','user_name','user_id',
    'date','date_raw','rating','useful_count','url',
    'source_file','source_sheet','source_row',
    'edition_basis','type_basis','dup_group_size'
]
raw_master = master_dedup[cols_out].copy()
raw_master.to_csv(STAGING/'raw_master.csv', index=False)

# to_check.xlsx: 미확인·충돌 행
to_check_rows = []
# 미확인 edition
for _, r in master_dedup[master_dedup['edition']=='미확인'].iterrows():
    to_check_rows.append({
        'reason': 'edition=미확인',
        'review_id': r['review_id'], 'type': r['type'],
        'edition_basis': r['edition_basis'],
        'url': r['url'],
        'source_file': r['source_file'], 'source_row': r['source_row'],
        'text_preview': str(r['text_raw'])[:200],
    })
# edition 충돌
for c in conflicts:
    to_check_rows.append({
        'reason': 'edition_conflict',
        'review_id': c['review_id'], 'type': c['type'],
        'edition_basis': ' | '.join(c['edition_bases']),
        'editions_found': ', '.join(c['editions_found']),
        'url': c['url'],
        'source_file': ' | '.join(c['source_files']),
        'text_preview': c['text_preview'],
    })
# 날짜 변환 실패
for _, r in master_dedup[master_dedup['date'].isna() & master_dedup['date_raw'].ne('')].iterrows():
    to_check_rows.append({
        'reason': 'date_parse_fail',
        'review_id': r['review_id'], 'type': r['type'],
        'date_raw': r['date_raw'],
        'source_file': r['source_file'], 'source_row': r['source_row'],
        'text_preview': str(r['text_raw'])[:200],
    })

if to_check_rows:
    to_check_df = pd.DataFrame(to_check_rows)
    to_check_df.to_excel(STAGING/'to_check.xlsx', index=False)
else:
    pd.DataFrame(columns=['reason','review_id','type','url','source_file',
                           'source_row','text_preview']).to_excel(STAGING/'to_check.xlsx', index=False)

# column_mapping.csv (파일별 원본 열 → 통일 스키마)
mapping_rows = [
    # 단평 세 파일 공통
    ('*_comment_*.xlsx', 'comment_id',  'review_id',    '정수'),
    ('*_comment_*.xlsx', 'username',    'user_name',    '문자'),
    ('*_comment_*.xlsx', 'user_url',    'user_id (추출)', 'people/USER_ID/'),
    ('*_comment_*.xlsx', 'rating',      'rating',       '0-5, 0은 미평점'),
    ('*_comment_*.xlsx', 'date',        'date, date_raw','datetime 변환'),
    ('*_comment_*.xlsx', 'location',    '(제외)',       '대부분 nan, 통일 스키마 외'),
    ('*_comment_*.xlsx', 'content',     'text_raw',     '원본 보존'),
    ('*_comment_*.xlsx', 'votes',       'useful_count', '단평 공감수'),
    ('*_comment_*.xlsx', 'source',      '(제외)',       '수집 소스, 통일 스키마 외'),
    # 장평 두 파일 공통
    ('*_review_*.xlsx',  'review_id',   'review_id',    '정수'),
    ('*_review_*.xlsx',  'username',    'user_name',    '문자'),
    ('*_review_*.xlsx',  'rating',      'rating',       '0-5'),
    ('*_review_*.xlsx',  'date',        'date, date_raw','YYYY-MM-DD'),
    ('*_review_*.xlsx',  'title',       'title',        '장평 제목'),
    ('*_review_*.xlsx',  'publisher',   'edition 판정에 사용', 'publisher nan = 자기 판본'),
    ('*_review_*.xlsx',  'useful',      'useful_count', '유용 수'),
    ('*_review_*.xlsx',  'useless',     '(제외)',       '통일 스키마 외'),
    ('*_review_*.xlsx',  'replies',     '(제외)',       '통일 스키마 외'),
    ('*_review_*.xlsx',  'content',     'text_raw',     '원본 보존'),
    ('*_review_*.xlsx',  'content_length','(제외)',     '통일 스키마 외'),
]
pd.DataFrame(mapping_rows, columns=['file_pattern','source_column','mapped_to','note']).to_csv(
    STAGING/'column_mapping.csv', index=False)

# ─── 6. inventory_report.md ────────────────────────────────────────────────
# 판본 x 유형 분포
pivot = raw_master.pivot_table(index='edition', columns='type', values='review_id',
                                 aggfunc='count', fill_value=0)
# 날짜 범위 (판본·유형별)
date_range = raw_master.groupby(['edition','type'])['date'].agg(['min','max','count'])

report = []
report.append("# 0단계 원자료 정리 보고 — inventory_report.md\n")
report.append(f"작성: 2026-12-05 (자동 생성)\n")
report.append(f"스크립트: code/stage0_organize/00_organize.py\n")
report.append(f"입력 디렉토리: data/raw/\n")
report.append(f"출력 디렉토리: data/staging/\n")

report.append("## 1. 파일 목록\n")
for fs in file_summary:
    report.append(f"- `{fs['file']}` · 시트 `{fs['sheet']}` · {fs['rows']}행")
    report.append(f"  - 열: {fs['columns']}")
report.append("")
report.append("### 제외된 시트\n")
report.append("- `douban_comment_素食主义者_2013.xlsx` 의 두 번째 시트 `2021-20241009` (96행)")
report.append("  - `단평` 시트의 **완전 부분집합** (comment_id 96/96 겹침) → 중복이므로 로드 제외\n")

report.append("## 2. 판본 × 유형 분포 (중복 제거 후)\n")
report.append("```")
report.append(pivot.to_string())
report.append("```\n")

report.append("## 3. 날짜 범위 (판본·유형별)\n")
report.append("```")
report.append(date_range.to_string())
report.append("```\n")
report.append(f"- 날짜 변환 실패: **{n_date_fail}건**\n")

report.append("## 4. 중복과 충돌\n")
report.append(f"- 원본 전체 행: {len(master_raw)}")
report.append(f"- 중복 제거 후: {len(master_dedup)}")
report.append(f"- 제거된 중복 행: **{n_removed}건**\n")
report.append(f"### 중복 그룹 통계 (같은 type+review_id가 여러 파일에 나타난 경우)\n")
dup_sum = (master_raw.groupby(['type','is_duplicate_group']).size().unstack(fill_value=0))
report.append("```")
report.append(dup_sum.to_string())
report.append("```\n")
report.append(f"### edition 충돌 (같은 review_id가 서로 다른 판본으로 판정됨)\n")
report.append(f"- 충돌 건수: **{len(conflicts)}건**\n")

report.append("## 5. 미확인 행\n")
unknown_ed = (master_dedup['edition']=='미확인').sum()
report.append(f"- edition 미확인: **{unknown_ed}건**\n")

report.append("## 6. 외국어 판본 등 (분석 대상 외)\n")
other = master_dedup[master_dedup['edition'].isin(
    ['other_lang_en','other_lang_ko','other_lang_ja','2023_reprint'])]
if len(other):
    other_sum = other.groupby(['edition','type']).size().unstack(fill_value=0)
    report.append("```")
    report.append(other_sum.to_string())
    report.append("```\n")
report.append(
    "- 외국어 판본과 2023 재판은 `raw_master.csv`에 보존되어 있다. 분석 단계에서 "
    "`edition in ['2013','2016','2021']` 조건으로 필터링한다.\n"
)

report.append("## 7. 판본 판정 규칙 요약\n")
report.append("### 단평\n")
report.append("- 세 파일의 comment_id가 서로 겹치지 않음을 확인했으므로, "
              "**파일 이름의 판본**을 그대로 사용.\n")
report.append("### 장평\n")
report.append("- 두 파일(2013, 2021)의 review_id가 거의 완전 겹침(2295/2296). "
              "같은 리뷰 pool로 보고, `publisher` 열로 판본 판정.")
report.append("- `publisher`가 nan이면 **해당 파일의 판본 = 자기 판본**으로 간주 "
              "(사용자 전수 확인 결과: 2013 파일 nan 49건 = 2013중경판, "
              "2021 파일 nan 2156건 = 2021사천판).")
report.append("- `publisher`가 있으면 그 publisher의 판본:\n"
              "  - `重庆*` → 2013, `四川*` → 2021, `漫遊*2016版` → 2016")
report.append("- `漫遊者2023版`은 2016 재판이지만 분석 범위 밖(`2023_reprint`로 분류)")
report.append("- `Hogarth`, `Granta`, `창비`, `cuon`은 외국어 판본으로 분류")
report.append("- 그 외는 **미확인**\n")

report.append("## 8. 출력 파일\n")
report.append("- `data/staging/raw_master.csv` — 통일 스키마 전체 레코드")
report.append("- `data/staging/column_mapping.csv` — 원본 열 → 통일 스키마 대응")
report.append("- `data/staging/to_check.xlsx` — 미확인·충돌·날짜실패 행 (사용자 수동 확인 대상)")
report.append("- `data/staging/inventory_report.md` — 본 보고서\n")

report.append("## 9. 다음 단계 (사용자 확인 후)\n")
report.append("- `to_check.xlsx`의 미확인·충돌 행을 사용자가 검토한 뒤 전처리 단계로 넘어간다.")
report.append("- 전처리 단계부터 텍스트 정리, 날짜 필터, 분석 대상 필터링을 적용한다.\n")

with open(STAGING/'inventory_report.md', 'w', encoding='utf-8') as f:
    f.write('\n'.join(report))

# ─── 요약 콘솔 출력 ────────────────────────────────────────────────────────
print("="*78)
print(" 0단계 원자료 정리 완료")
print("="*78)
print(f"\n입력: data/raw/ ({len(FILES)} 파일)")
print(f"출력: data/staging/")
print(f"  - raw_master.csv ({len(raw_master)} 행)")
print(f"  - column_mapping.csv")
print(f"  - to_check.xlsx ({len(to_check_rows)} 행)")
print(f"  - inventory_report.md")
print(f"\n원본 전체 행: {len(master_raw)}")
print(f"중복 제거: {n_removed}")
print(f"최종: {len(master_dedup)}")
print(f"\n판본 × 유형:")
print(pivot.to_string())
print(f"\n미확인 edition: {unknown_ed}")
print(f"edition 충돌: {len(conflicts)}")
print(f"날짜 변환 실패: {n_date_fail}")
print(f"\n→ to_check.xlsx를 확인한 뒤 전처리 단계로 넘어간다.")
