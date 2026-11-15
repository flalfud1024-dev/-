"""
단평(short comment) 3개 파일 분석 + 장평과 통합 리포트
"""
import pandas as pd
from pathlib import Path

UPLOAD_DIR = Path("/root/.claude/uploads/b7778a8c-4fe2-5365-bdb4-309a2df25733")

comment_files = {
    "2013": UPLOAD_DIR / "80598f8a-douban_comment_______2013.xlsx",
    "2016": UPLOAD_DIR / "f9de7f5d-douban_comment_____2016.xlsx",
    "2021": UPLOAD_DIR / "65984d92-douban_comment_____2021.xlsx",
}

review_files = {
    "2013": UPLOAD_DIR / "e63edcdf-douban_review_______2013.xlsx",
    "2016": UPLOAD_DIR / "82226fc2-douban_review_____2016.xlsx",
    "2021": UPLOAD_DIR / "786b1cdd-douban_review_____2021.xlsx",
}

# ─── 1. 단평 파일 구조 ───
print("="*72)
print("【1】 단평 파일 기본 구조")
print("="*72)
comment_dfs = {}
for v, p in comment_files.items():
    xl = pd.ExcelFile(p)
    print(f"\n📄 {v}본 : {p.name}  ({p.stat().st_size/1024:.1f} KB)")
    print(f"   시트: {xl.sheet_names}")
    df = pd.read_excel(p, sheet_name=xl.sheet_names[0])
    comment_dfs[v] = df
    print(f"   행 수: {len(df)}")
    print(f"   컬럼: {list(df.columns)}")
    print(f"   첫 2행:")
    for i, row in df.head(2).iterrows():
        print(f"     [{i}] {dict(row)}")

# ─── 2. 단평 세 파일 중복/고유 리뷰 비교 ───
print("\n"+"="*72)
print("【2】 단평 세 파일 비교 (판본별 분리 여부 확인)")
print("="*72)
id_col = None
for cand in ['comment_id', 'review_id', 'id']:
    if all(cand in df.columns for df in comment_dfs.values()):
        id_col = cand
        break

if id_col:
    ids = {v: set(df[id_col]) for v, df in comment_dfs.items()}
    print(f"ID 컬럼: {id_col}")
    print(f"2013 고유: {len(ids['2013'])}개")
    print(f"2016 고유: {len(ids['2016'])}개")
    print(f"2021 고유: {len(ids['2021'])}개")
    print(f"2013 ∩ 2016 공통: {len(ids['2013'] & ids['2016'])}개")
    print(f"2013 ∩ 2021 공통: {len(ids['2013'] & ids['2021'])}개")
    print(f"2016 ∩ 2021 공통: {len(ids['2016'] & ids['2021'])}개")
    print(f"세 파일 모두 공통: {len(ids['2013'] & ids['2016'] & ids['2021'])}개")
    print(f"세 파일 완전 동일? {ids['2013'] == ids['2016'] == ids['2021']}")

# ─── 3. 각 파일 상세 통계 ───
print("\n"+"="*72)
print("【3】 각 단평 파일 상세 통계")
print("="*72)
for v, df in comment_dfs.items():
    print(f"\n📁 {v}본 단평 ({len(df)}건):")

    # 날짜
    if 'date' in df.columns:
        print(f"  날짜 범위: {df['date'].min()} ~ {df['date'].max()}")
    # 평점
    if 'rating' in df.columns:
        print(f"  평점 분포:")
        for r, c in df['rating'].value_counts().sort_index().items():
            print(f"    {r}점: {c}건 ({c/len(df)*100:.1f}%)")
        print(f"  평균 평점 (0 제외): {df[df['rating']>0]['rating'].mean():.2f}")

    # publisher
    if 'publisher' in df.columns:
        print(f"  publisher 분포 (상위 10):")
        for pub, cnt in df['publisher'].value_counts(dropna=False).head(10).items():
            print(f"    {str(pub)[:45]:<45}  {cnt:>4}  ({cnt/len(df)*100:.1f}%)")

    # content length
    for col in ['content', 'text', 'comment']:
        if col in df.columns:
            lens = df[col].fillna('').astype(str).str.len()
            print(f"  본문 길이 ({col}): 평균 {lens.mean():.0f}자, 중앙값 {lens.median():.0f}자, 최대 {lens.max()}자")
            break

    # 결측
    nulls = df.isnull().sum()
    for col, n in nulls.items():
        if n > 0:
            print(f"  결측 {col}: {n}건 ({n/len(df)*100:.1f}%)")

# ─── 4. Nobel 전후 ───
print("\n"+"="*72)
print("【4】 Nobel 전후 (2024-10-10)")
print("="*72)
NOBEL = "2024-10-10"
for v, df in comment_dfs.items():
    if 'date' in df.columns:
        df['date_str'] = df['date'].astype(str)
        pre = (df['date_str'] < NOBEL).sum()
        post = (df['date_str'] >= NOBEL).sum()
        print(f"  {v}본 단평: Pre-Nobel {pre} ({pre/len(df)*100:.1f}%) | Post-Nobel {post} ({post/len(df)*100:.1f}%)")

# ─── 5. 단평+장평 전체 요약 ───
print("\n"+"="*72)
print("【5】 장평 vs 단평 전체 요약")
print("="*72)
print(f"{'':10} {'단평':>10} {'장평':>10}")
for v in ['2013', '2016', '2021']:
    n_c = len(comment_dfs[v])
    r_df = pd.read_excel(review_files[v], sheet_name=0)
    n_r = len(r_df)
    print(f"  {v}본   {n_c:>10}      {n_r:>10}")
