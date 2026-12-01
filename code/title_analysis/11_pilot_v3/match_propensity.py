"""
Propensity matching: 2013 장평 리뷰와 비슷한 특성의 2021 장평 리뷰만 매칭.
매칭 변수: 리뷰 글자수, 리뷰 내 영혜 문장 수 (자동 분류 결과 미사용, 순환 방지)
거리: Mahalanobis (공분산 기반)
매칭: 각 2013 리뷰에 1:K (K=3) 복원 없이, 전체 매칭 풀에서 중복 제거
"""
import pandas as pd
import numpy as np
from pathlib import Path

SEED = 42
rng = np.random.default_rng(SEED)
K = 3

OUT = Path("/home/user/-/data/title_analysis/pilot_v3")
full = pd.read_csv(OUT/'classified_full_v3.csv')
full['date'] = pd.to_datetime(full['date'], errors='coerce')
full['version'] = full['version'].astype(str)

# 플래그
full['is_rebel_inst'] = (full['category']=='저항_이념적_대상').astype(int)
full['is_rebel_pers'] = (full['category']=='저항_개인적_대상').astype(int)
full['is_rebel_total'] = full['is_rebel_inst'] + full['is_rebel_pers']
full['is_choice'] = (full['category']=='선택_주체성').astype(int)
full['is_path'] = (full['category']=='병리').astype(int)
full['is_ideo_axis'] = full['ideology_axis'].astype(int)

pool = full[full['category']!='혼합'].copy()

PA = (pd.Timestamp('2021-01-01'), pd.Timestamp('2024-10-09'))

# 정렬 A 장평만
jang = pool[(pool['type']=='장평') & (pool['date']>=PA[0]) & (pool['date']<=PA[1])].copy()

# 원본 리뷰 길이 필요 (문장 수 이상)
corpus = pd.read_pickle("/home/user/-/data/title_analysis/corpus.pkl")
corpus['date'] = pd.to_datetime(corpus['date'], errors='coerce')
corpus['content'] = corpus['content'].fillna('').astype(str)
corpus['content_len'] = corpus['content'].str.len()

# 리뷰 단위 집계
doc = jang.groupby(['doc_id','version']).agg(
    n_sent=('sent_id','count'),
    n_rebel_inst=('is_rebel_inst','sum'),
    n_rebel_pers=('is_rebel_pers','sum'),
    n_rebel_total=('is_rebel_total','sum'),
    n_choice=('is_choice','sum'),
    n_path=('is_path','sum'),
    n_ideo_axis=('is_ideo_axis','sum'),
).reset_index()

# 리뷰 글자수 조인
doc_len = corpus[['doc_id','content_len']].drop_duplicates(subset='doc_id')
doc = doc.merge(doc_len, on='doc_id', how='left')

d13 = doc[doc['version']=='2013'].reset_index(drop=True)
d21 = doc[doc['version']=='2021'].reset_index(drop=True)

print(f"매칭 전: 2013 {len(d13)} 리뷰, 2021 {len(d21)} 리뷰")
print(f"\n[2013 특성 분포]")
print(d13[['content_len','n_sent']].describe().round(1))
print(f"\n[2021 특성 분포]")
print(d21[['content_len','n_sent']].describe().round(1))

# Mahalanobis 매칭
# 2013·2021 전체 리뷰의 공분산 행렬로 표준화
X_all = doc[['content_len','n_sent']].values
mean = X_all.mean(axis=0)
cov = np.cov(X_all.T)
cov_inv = np.linalg.inv(cov)

def mahalanobis(x, y):
    d = x - y
    return float(d @ cov_inv @ d)

# 매칭: 각 2013 리뷰에 대해 가장 가까운 K=3 2021 리뷰, 전체 매칭 집합에서 중복 제거
X13 = d13[['content_len','n_sent']].values
X21 = d21[['content_len','n_sent']].values

matched_ids = set()
match_pairs = []
for i, x13_row in enumerate(X13):
    dists = np.array([mahalanobis(x13_row, x21_row) for x21_row in X21])
    # 가까운 순으로 K개, 이미 매칭된 것은 건너뛰기
    order = np.argsort(dists)
    taken = 0
    for j in order:
        if taken >= K: break
        d21_id = d21.iloc[j]['doc_id']
        if d21_id not in matched_ids:
            matched_ids.add(d21_id)
            match_pairs.append({
                'id_2013': d13.iloc[i]['doc_id'],
                'len_2013': d13.iloc[i]['content_len'],
                'nsent_2013': d13.iloc[i]['n_sent'],
                'id_2021': d21_id,
                'len_2021': d21.iloc[j]['content_len'],
                'nsent_2021': d21.iloc[j]['n_sent'],
                'mahalanobis_dist': dists[j],
                'rank': taken+1,
            })
            taken += 1

pairs_df = pd.DataFrame(match_pairs)
pairs_df.to_csv(OUT/'match_pairs.csv', index=False)
print(f"\n매칭 완료: 2013 {len(d13)} 리뷰 × K={K} → 2021 매칭 {len(matched_ids)} 리뷰")
print(f"\n매칭 쌍 샘플:")
print(pairs_df.head(10).round(2).to_string(index=False))

# 매칭 후 2021 집합
d21_matched = d21[d21['doc_id'].isin(matched_ids)].reset_index(drop=True)

print(f"\n[매칭 후 2021 특성]")
print(d21_matched[['content_len','n_sent']].describe().round(1))

# 매칭 전후 수치 비교
def summarize_doc(doc_sub, label):
    N = len(doc_sub)
    n_sent_total = doc_sub['n_sent'].sum()
    summary = {
        'group': label,
        'N_reviews': N,
        'N_sentences': int(n_sent_total),
        'rebel_inst': int(doc_sub['n_rebel_inst'].sum()),
        'rebel_pers': int(doc_sub['n_rebel_pers'].sum()),
        'rebel_total': int(doc_sub['n_rebel_total'].sum()),
        'choice': int(doc_sub['n_choice'].sum()),
        'path': int(doc_sub['n_path'].sum()),
        'ideo_axis': int(doc_sub['n_ideo_axis'].sum()),
    }
    # 비율 (문장 단위)
    if n_sent_total > 0:
        summary['pct_rebel_inst'] = round(summary['rebel_inst']/n_sent_total, 4)
        summary['pct_rebel_pers'] = round(summary['rebel_pers']/n_sent_total, 4)
        summary['pct_rebel_total'] = round(summary['rebel_total']/n_sent_total, 4)
        summary['pct_choice'] = round(summary['choice']/n_sent_total, 4)
        summary['pct_path'] = round(summary['path']/n_sent_total, 4)
    denom = summary['ideo_axis'] + summary['choice']
    summary['ratio_ideo'] = round(summary['ideo_axis']/denom, 4) if denom>0 else None
    return summary

rows = [
    summarize_doc(d13, '2013 (전체 10)'),
    summarize_doc(d21, '2021 매칭 전 (430)'),
    summarize_doc(d21_matched, f'2021 매칭 후 ({len(d21_matched)})'),
]
summary_df = pd.DataFrame(rows)
print(f"\n{'='*78}")
print(f" 매칭 전후 비교")
print(f"{'='*78}")
print(summary_df.to_string(index=False))
summary_df.to_csv(OUT/'match_summary.csv', index=False)

print(f"\n저장: match_pairs.csv, match_summary.csv")
