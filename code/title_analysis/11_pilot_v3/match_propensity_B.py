"""
Propensity matching: 쌍 B (출간 후 경과 각 45개월) 장평.
2013 장평 (2013-10-01 ~ 2017-06-30) × K=3 매칭 vs 2021 장평 (2021-01 ~ Nobel 전).
매칭 변수: 리뷰 글자수, 영혜 문장 수.
"""
import pandas as pd
import numpy as np
from pathlib import Path

SEED = 42
K = 3

OUT = Path("/home/user/-/data/title_analysis/pilot_v3")
full = pd.read_csv(OUT/'classified_full_v3.csv')
full['date'] = pd.to_datetime(full['date'], errors='coerce')
full['version'] = full['version'].astype(str)

full['is_rebel_inst'] = (full['category']=='저항_이념적_대상').astype(int)
full['is_rebel_pers'] = (full['category']=='저항_개인적_대상').astype(int)
full['is_rebel_total'] = full['is_rebel_inst'] + full['is_rebel_pers']
full['is_choice'] = (full['category']=='선택_주체성').astype(int)
full['is_path'] = (full['category']=='병리').astype(int)
full['is_ideo_axis'] = full['ideology_axis'].astype(int)

pool = full[full['category']!='혼합'].copy()

PB13 = (pd.Timestamp('2013-10-01'), pd.Timestamp('2017-06-30'))
PB21 = (pd.Timestamp('2021-01-01'), pd.Timestamp('2024-10-09'))

d13_s = pool[(pool['version']=='2013') & (pool['type']=='장평') &
             (pool['date']>=PB13[0]) & (pool['date']<=PB13[1])].copy()
d21_s = pool[(pool['version']=='2021') & (pool['type']=='장평') &
             (pool['date']>=PB21[0]) & (pool['date']<=PB21[1])].copy()

corpus = pd.read_pickle("/home/user/-/data/title_analysis/corpus.pkl")
corpus['content'] = corpus['content'].fillna('').astype(str)
corpus['content_len'] = corpus['content'].str.len()
doc_len = corpus[['doc_id','content_len']].drop_duplicates(subset='doc_id')

def doc_agg(df_s):
    doc = df_s.groupby(['doc_id','version']).agg(
        n_sent=('sent_id','count'),
        n_rebel_inst=('is_rebel_inst','sum'),
        n_rebel_pers=('is_rebel_pers','sum'),
        n_rebel_total=('is_rebel_total','sum'),
        n_choice=('is_choice','sum'),
        n_path=('is_path','sum'),
        n_ideo_axis=('is_ideo_axis','sum'),
    ).reset_index()
    return doc.merge(doc_len, on='doc_id', how='left')

d13 = doc_agg(d13_s).reset_index(drop=True)
d21 = doc_agg(d21_s).reset_index(drop=True)

print(f"쌍 B 매칭 전: 2013 {len(d13)} 리뷰, 2021 {len(d21)} 리뷰")
print(f"\n[2013 특성]")
print(d13[['content_len','n_sent']].describe().round(1))
print(f"\n[2021 특성]")
print(d21[['content_len','n_sent']].describe().round(1))

# Mahalanobis (쌍 B 전체 리뷰 기반)
all_doc = pd.concat([d13, d21])
X_all = all_doc[['content_len','n_sent']].values
cov = np.cov(X_all.T)
cov_inv = np.linalg.inv(cov)

def mahalanobis(x, y):
    d = x - y
    return float(d @ cov_inv @ d)

X13 = d13[['content_len','n_sent']].values
X21 = d21[['content_len','n_sent']].values

matched_ids = set()
pairs = []
for i, x13 in enumerate(X13):
    dists = np.array([mahalanobis(x13, x21) for x21 in X21])
    order = np.argsort(dists)
    taken = 0
    for j in order:
        if taken >= K: break
        did = d21.iloc[j]['doc_id']
        if did not in matched_ids:
            matched_ids.add(did)
            pairs.append({
                'id_2013': d13.iloc[i]['doc_id'],
                'len_2013': d13.iloc[i]['content_len'],
                'nsent_2013': d13.iloc[i]['n_sent'],
                'id_2021': did,
                'len_2021': d21.iloc[j]['content_len'],
                'nsent_2021': d21.iloc[j]['n_sent'],
                'mahalanobis_dist': dists[j],
                'rank': taken+1,
            })
            taken += 1

pairs_df = pd.DataFrame(pairs)
pairs_df.to_csv(OUT/'match_pairs_B.csv', index=False)
print(f"\n매칭: 2013 {len(d13)} × K={K} → 2021 매칭 {len(matched_ids)}")
print("\n매칭 쌍 샘플:")
print(pairs_df.head(10).round(2).to_string(index=False))

d21_matched = d21[d21['doc_id'].isin(matched_ids)].reset_index(drop=True)
print(f"\n[매칭 후 2021 특성]")
print(d21_matched[['content_len','n_sent']].describe().round(1))

def summarize(doc_sub, label):
    N = len(doc_sub); ns = doc_sub['n_sent'].sum()
    row = {
        'group': label, 'N_reviews': N, 'N_sentences': int(ns),
        'rebel_inst': int(doc_sub['n_rebel_inst'].sum()),
        'rebel_pers': int(doc_sub['n_rebel_pers'].sum()),
        'rebel_total': int(doc_sub['n_rebel_total'].sum()),
        'choice': int(doc_sub['n_choice'].sum()),
        'path': int(doc_sub['n_path'].sum()),
        'ideo_axis': int(doc_sub['n_ideo_axis'].sum()),
    }
    if ns > 0:
        for k in ['rebel_inst','rebel_pers','rebel_total','choice','path']:
            row[f'pct_{k}'] = round(row[k]/ns, 4)
    denom = row['ideo_axis'] + row['choice']
    row['ratio_ideo'] = round(row['ideo_axis']/denom, 4) if denom>0 else None
    return row

rows = [
    summarize(d13, f'2013 쌍 B 전체 ({len(d13)})'),
    summarize(d21, f'2021 쌍 B 매칭 전 ({len(d21)})'),
    summarize(d21_matched, f'2021 쌍 B 매칭 후 ({len(d21_matched)})'),
]
summary = pd.DataFrame(rows)
print(f"\n{'='*78}\n 쌍 B 매칭 전후 비교\n{'='*78}")
print(summary.to_string(index=False))
summary.to_csv(OUT/'match_summary_B.csv', index=False)
print(f"\n저장: match_pairs_B.csv, match_summary_B.csv")
