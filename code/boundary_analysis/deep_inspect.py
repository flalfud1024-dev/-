"""
세 파일 상세 비교 — 의심 지점 검증
"""
import pandas as pd
from pathlib import Path

UPLOAD_DIR = Path("/root/.claude/uploads/b7778a8c-4fe2-5365-bdb4-309a2df25733")

files = {
    "2013": UPLOAD_DIR / "e63edcdf-douban_review_______2013.xlsx",
    "2016": UPLOAD_DIR / "82226fc2-douban_review_____2016.xlsx",
    "2021": UPLOAD_DIR / "786b1cdd-douban_review_____2021.xlsx",
}

dfs = {}
for v, p in files.items():
    dfs[v] = pd.read_excel(p, sheet_name="장평")

# ─── 1. 세 파일이 완전 동일한가? ───
print("="*70)
print("【1】 세 파일 review_id 집합 비교")
print("="*70)
ids = {v: set(df['review_id']) for v, df in dfs.items()}
print(f"2013본 고유 review_id: {len(ids['2013'])}개")
print(f"2016본 고유 review_id: {len(ids['2016'])}개")
print(f"2021본 고유 review_id: {len(ids['2021'])}개")
print(f"2013 ∩ 2016 공통: {len(ids['2013'] & ids['2016'])}개")
print(f"2013 ∩ 2021 공통: {len(ids['2013'] & ids['2021'])}개")
print(f"2016 ∩ 2021 공통: {len(ids['2016'] & ids['2021'])}개")
print(f"세 파일 완전 동일: {ids['2013'] == ids['2016'] == ids['2021']}")

# ─── 2. publisher 분포 ───
print("\n"+"="*70)
print("【2】 각 파일 publisher 분포")
print("="*70)
for v, df in dfs.items():
    print(f"\n📁 {v}본 파일 publisher 분포 (상위 15):")
    pub_counts = df['publisher'].value_counts(dropna=False).head(15)
    for pub, cnt in pub_counts.items():
        pct = cnt / len(df) * 100
        print(f"  {str(pub)[:50]:<50}  {cnt:>5}  ({pct:5.1f}%)")

# ─── 3. 날짜 범위 및 rating 분포 ───
print("\n"+"="*70)
print("【3】 각 파일 날짜 범위 및 평점 분포")
print("="*70)
for v, df in dfs.items():
    print(f"\n📁 {v}본:")
    print(f"  날짜 최소: {df['date'].min()}")
    print(f"  날짜 최대: {df['date'].max()}")
    print(f"  평점 분포:")
    rating_counts = df['rating'].value_counts().sort_index()
    for r, c in rating_counts.items():
        print(f"    {r}점: {c}건 ({c/len(df)*100:.1f}%)")
    print(f"  평균 평점: {df['rating'].mean():.2f}")
    print(f"  content_length 평균: {df['content_length'].mean():.0f}자")
    print(f"  content_length 중앙값: {df['content_length'].median():.0f}자")

# ─── 4. Nobel 전후 분포 ───
print("\n"+"="*70)
print("【4】 Nobel 전후 (2024-10-10) 분포")
print("="*70)
NOBEL = "2024-10-10"
for v, df in dfs.items():
    df['is_post_nobel'] = df['date'] >= NOBEL
    pre = (~df['is_post_nobel']).sum()
    post = df['is_post_nobel'].sum()
    print(f"  {v}본: Pre-Nobel {pre}건 ({pre/len(df)*100:.1f}%)  |  Post-Nobel {post}건 ({post/len(df)*100:.1f}%)")

# ─── 5. publisher에 2013/2016/2021 매칭 ───
print("\n"+"="*70)
print("【5】 2013본 파일에서 publisher가 2013판본과 매칭되는 리뷰 추출")
print("="*70)
df_2013 = dfs['2013']
mask_2013 = df_2013['publisher'].astype(str).str.contains('2013|重庆', na=False)
mask_2016 = df_2013['publisher'].astype(str).str.contains('2016|漫遊', na=False)
mask_2021 = df_2013['publisher'].astype(str).str.contains('2021|四川', na=False)
mask_other = ~(mask_2013 | mask_2016 | mask_2021)
print(f"  '2013판본' 리뷰: {mask_2013.sum()}건")
print(f"  '2016판본' 리뷰: {mask_2016.sum()}건")
print(f"  '2021판본' 리뷰: {mask_2021.sum()}건")
print(f"  기타·불명·결측: {mask_other.sum()}건")
