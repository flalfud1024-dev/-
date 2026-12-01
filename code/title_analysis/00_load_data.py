"""
제목 분석 - 데이터 로드 및 기본 통계 (v2: 장평 자기 판본 분리 반영)
- 단평 3개 + 장평 3파일에서 자기 판본만 추출
- Nobel 전후 플래그 (데이터 보존, 해석 시 제외)
"""
import pandas as pd
from pathlib import Path

UPLOAD = Path("/root/.claude/uploads/b7778a8c-4fe2-5365-bdb4-309a2df25733")
OUT = Path("/home/user/-/data/title_analysis")
OUT.mkdir(parents=True, exist_ok=True)

NOBEL_DATE = pd.Timestamp("2024-10-10")

comment_files = {
    "2013": UPLOAD / "80598f8a-douban_comment_______2013.xlsx",
    "2016": UPLOAD / "f9de7f5d-douban_comment_____2016.xlsx",
    "2021": UPLOAD / "65984d92-douban_comment_____2021.xlsx",
}

review_files = {
    "2013": UPLOAD / "e63edcdf-douban_review_______2013.xlsx",
    "2016": UPLOAD / "82226fc2-douban_review_____2016.xlsx",
    "2021": UPLOAD / "786b1cdd-douban_review_____2021.xlsx",
}

# 각 장평 파일에서 자기 판본 리뷰 식별 규칙
# 자기 판본: publisher 비어있음 OR 자기 규칙 매칭. 他판본 명시는 제외
OWN_RULES = {
    '2013': ['重庆', '2013'],
    '2016': ['漫遊', '漫游', '2016'],
    '2021': ['四川', '2021'],
}
ALL_PUBS = ['四川', '漫遊', '漫游', '重庆', 'Hogarth', 'Granta', 'cuon', '창비']

def extract_own(df, v):
    df = df.copy()
    df['publisher'] = df['publisher'].fillna('').astype(str)
    own_mask = df['publisher'].eq('') | df['publisher'].str.contains('|'.join(OWN_RULES[v]), na=False)
    others = [p for p in ALL_PUBS if p not in OWN_RULES[v]]
    other_mask = df['publisher'].str.contains('|'.join(others), na=False)
    return df[own_mask & ~other_mask].copy()

print("="*78)
print(" Phase 1: 데이터 로드 (v2)")
print("="*78)

# 단평 로드
comments = {}
for v, p in comment_files.items():
    df = pd.read_excel(p)
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    df['nobel_phase'] = df['date'].apply(
        lambda d: 'post' if pd.notna(d) and d >= NOBEL_DATE else 'pre')
    df['version'] = v
    df['type'] = '단평'
    df = df.rename(columns={'comment_id':'doc_id', 'votes':'useful'})
    comments[v] = df
    print(f"[단평 {v}] N={len(df)} | 별점평균={df['rating'].mean():.2f} | pre={sum(df['nobel_phase']=='pre')} post={sum(df['nobel_phase']=='post')}")

# 장평 로드 (자기 판본만)
reviews = {}
for v, p in review_files.items():
    df_full = pd.read_excel(p)
    df = extract_own(df_full, v)
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    df['nobel_phase'] = df['date'].apply(
        lambda d: 'post' if pd.notna(d) and d >= NOBEL_DATE else 'pre')
    df['version'] = v
    df['type'] = '장평'
    df = df.rename(columns={'review_id':'doc_id'})
    reviews[v] = df
    print(f"[장평 {v}] N={len(df)} | 별점평균={df['rating'].mean():.2f} | pre={sum(df['nobel_phase']=='pre')} post={sum(df['nobel_phase']=='post')}")

# 통합
all_rows = []
cols = ['doc_id','username','rating','date','content','useful','nobel_phase','version','type']
for v in ['2013','2016','2021']:
    all_rows.append(comments[v][cols])
    all_rows.append(reviews[v][cols])

all_df = pd.concat(all_rows, ignore_index=True)
all_df['content'] = all_df['content'].fillna('').astype(str)
all_df['content_len'] = all_df['content'].str.len()
all_df.to_pickle(OUT / 'corpus.pkl')
all_df.to_csv(OUT / 'corpus.csv', index=False)

print(f"\n{'='*78}")
print(f" 통합 코퍼스: {len(all_df)}건")
print(f"{'='*78}")

ct = all_df.groupby(['version','type']).size().unstack(fill_value=0)
ct['total'] = ct.sum(axis=1)
print(f"\n[최종 N 교차표]")
print(ct)

print(f"\n[분량 통계 (글자수 평균)]")
print(all_df.groupby(['version','type'])['content_len'].describe()[['mean','50%','max']].round(0))

print(f"\n[별점 평균]")
print(all_df.groupby(['version','type'])['rating'].agg(['mean','count']).round(2))
