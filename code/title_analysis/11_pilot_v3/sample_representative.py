"""
범주별 대표 문장 샘플링: 교수님 미팅용.
각 범주 × 판본별로 5건씩, 리뷰 공감수 높은 순.
"""
import pandas as pd
from pathlib import Path

OUT = Path("/home/user/-/data/title_analysis/pilot_v3")
full = pd.read_csv(OUT/'classified_full_v3.csv')
full['date'] = pd.to_datetime(full['date'], errors='coerce')
full['version'] = full['version'].astype(str)

# 정렬 A 장평 (가장 N 큰 비교)
jang = full[(full['type']=='장평') &
            (full['date']>=pd.Timestamp('2021-01-01')) &
            (full['date']<=pd.Timestamp('2024-10-09'))].copy()

print("="*78)
print(" 범주별 대표 문장 샘플링 (정렬 A 장평)")
print("="*78)

samples = []
for v in ['2013','2021']:
    for cat in ['저항_이념적_대상','저항_개인적_대상','선택_주체성','병리']:
        sub = jang[(jang['version']==v) & (jang['category']==cat)].copy()
        sub = sub.sort_values('useful', ascending=False, na_position='last')
        take = min(5, len(sub))
        for _, r in sub.head(take).iterrows():
            samples.append({
                'version': v,
                'category': cat,
                'sent_id': r['sent_id'],
                'doc_id': r['doc_id'],
                'date': r['date'],
                'useful': r['useful'],
                'rating': r['rating'],
                'action_hits': r['action_hits'],
                'inst_hits': r['inst_hits'],
                'pers_hits': r['pers_hits'],
                'ideo_term_hits': r['ideo_term_hits'],
                'path_hits': r['path_hits'],
                'prev_sent': r['prev_sent'][:100] if isinstance(r['prev_sent'], str) else '',
                'sent': r['sent'],
                'next_sent': r['next_sent'][:100] if isinstance(r['next_sent'], str) else '',
            })

samples_df = pd.DataFrame(samples)
samples_df.to_csv(OUT/'samples_by_category.csv', index=False)

# 콘솔 출력
for v in ['2013','2021']:
    for cat in ['저항_이념적_대상','저항_개인적_대상','선택_주체성','병리']:
        sub = samples_df[(samples_df['version']==v) & (samples_df['category']==cat)]
        print(f"\n--- [{v}] [{cat}] {len(sub)}건 ---")
        for i, r in sub.iterrows():
            # 매칭 어휘 요약
            hits = []
            if isinstance(r['action_hits'], str) and r['action_hits']: hits.append(f"행위:{r['action_hits']}")
            if isinstance(r['inst_hits'], str) and r['inst_hits']: hits.append(f"제도:{r['inst_hits']}")
            if isinstance(r['pers_hits'], str) and r['pers_hits']: hits.append(f"사람:{r['pers_hits']}")
            if isinstance(r['ideo_term_hits'], str) and r['ideo_term_hits']: hits.append(f"이념:{r['ideo_term_hits']}")
            if isinstance(r['path_hits'], str) and r['path_hits']: hits.append(f"병리:{r['path_hits']}")
            print(f"  [useful={int(r['useful']) if pd.notna(r['useful']) else '-'}] {' | '.join(hits)}")
            print(f"    문장: {r['sent'][:200]}")

print(f"\n저장: {OUT}/samples_by_category.csv ({len(samples_df)}건)")
