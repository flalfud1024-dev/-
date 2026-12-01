"""
파일럿 분석 v1.0: 2013 素食主义者 vs 2021 素食者
사용자 프로토콜 (2026-12-02) 준수.
가시화 없음. 수치와 판정만. 해석 없음.
"""
import pandas as pd
import numpy as np
import re
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
from vocab_v1 import (VOCAB_A, VOCAB_B, VOCAB_C_EXCLUDED,
                       COMPOUND_主义, YEONGHYE_REFS, OTHER_VERSION_MARKERS)

# ── Config ──
CFG = {
    'version': 'v1.0', 'seed': 42, 'window': 20,
    'min_length_jang': 200, 'min_length_dan': 0,
    'nobel_cutoff': pd.Timestamp('2024-10-10'),
    'period_A': (pd.Timestamp('2021-01-01'), pd.Timestamp('2024-10-09')),
    'period_B_2013': (pd.Timestamp('2013-10-01'), pd.Timestamp('2017-06-30')),
    'period_B_2021': (pd.Timestamp('2021-01-01'), pd.Timestamp('2024-10-09')),
    'n_bootstrap': 1000,
}
np.random.seed(CFG['seed'])

OUT = Path("/home/user/-/data/title_analysis/pilot_v1")
OUT.mkdir(parents=True, exist_ok=True)
DATA = Path("/home/user/-/data/title_analysis")
corpus = pd.read_pickle(DATA / 'corpus.pkl')
corpus['date'] = pd.to_datetime(corpus['date'], errors='coerce')
corpus['content'] = corpus['content'].fillna('').astype(str)

# ─────────────────────────────────────────────────────────
# 1. 판본 귀속 확인 — 혼동 리뷰 식별
# ─────────────────────────────────────────────────────────
def detect_confusion(row):
    text = row['content']
    v = row['version']
    confusions = []
    for mk in OTHER_VERSION_MARKERS.values():
        for kw in mk:
            if kw in text:
                # 자기 판본 지시어는 혼동 아님
                if v=='2013' and kw in OTHER_VERSION_MARKERS['2013_mentions']: continue
                if v=='2021' and kw in OTHER_VERSION_MARKERS['2021_mentions']: continue
                confusions.append(kw)
    return confusions

corpus['other_version_markers'] = corpus.apply(detect_confusion, axis=1)
corpus['has_confusion'] = corpus['other_version_markers'].apply(len) > 0

# 2013·2021만 유지
corpus = corpus[corpus['version'].isin(['2013','2021'])].copy()

# ─────────────────────────────────────────────────────────
# 2. 리뷰 정제
# ─────────────────────────────────────────────────────────
# 노벨 전
corpus = corpus[corpus['date'] < CFG['nobel_cutoff']].copy()
# 날짜 결측 제외
corpus = corpus[corpus['date'].notna()].copy()

# 중복 (doc_id 기준)
before_dedup = len(corpus)
corpus = corpus.drop_duplicates(subset=['doc_id']).copy()
dedup_removed = before_dedup - len(corpus)

# 같은 사용자 반복 게시 (username+content 기준, 2개 이상 중 1개만 남김)
before_user = len(corpus)
corpus = corpus.drop_duplicates(subset=['username','content']).copy()
user_dup_removed = before_user - len(corpus)

# 최소 길이
corpus['content_len'] = corpus['content'].str.len()
before_len = len(corpus)
corpus = corpus[
    ((corpus['type']=='장평') & (corpus['content_len'] >= CFG['min_length_jang'])) |
    ((corpus['type']=='단평') & (corpus['content_len'] >= CFG['min_length_dan']))
].copy()
len_removed = before_len - len(corpus)

# 판본 혼동 별도 집계
confused = corpus[corpus['has_confusion']].copy()
clean = corpus[~corpus['has_confusion']].copy()

# 제목 문자열 제거 (어휘 집계 전)
TITLE_STRS = ['《素食主义者》','《素食者》','《素食》',
              '"素食主义者"','"素食者"', "'素食主义者'","'素食者'",
              '素食主义者','素食者']
def strip_titles(t):
    for s in TITLE_STRS: t = t.replace(s, '  ')
    return t
clean['content_s'] = clean['content'].apply(strip_titles)

# ─────────────────────────────────────────────────────────
# 표 1: 정제 과정
# ─────────────────────────────────────────────────────────
print("="*78)
print(" 표 1. 판본별 정제 과정")
print("="*78)
tab1 = pd.DataFrame([
    {'단계': '원본 (단평+장평)', '2013': 451+49, '2021': 1363+2156},
    {'단계': 'Nobel 이전 + 날짜 유효', '2013': ((corpus['version']=='2013')).sum(), '2021': ((corpus['version']=='2021')).sum()},
    {'단계': '판본 혼동 (별도)', '2013': ((confused['version']=='2013')).sum(), '2021': ((confused['version']=='2021')).sum()},
    {'단계': '정제 후 최종 (단평+장평)', '2013': (clean['version']=='2013').sum(), '2021': (clean['version']=='2021').sum()},
])
print(tab1.to_string(index=False))
print(f"\n정제 제거: 중복 {dedup_removed}, 동일 사용자 반복 {user_dup_removed}, 최소 길이 미달 {len_removed}")

# 유형별 분해
print("\n[유형별 최종 N]")
tab1_type = clean.groupby(['version','type']).agg(
    N=('doc_id','count'),
    min_date=('date','min'),
    max_date=('date','max'),
    median_len=('content_len','median'),
    q1_len=('content_len', lambda x: x.quantile(0.25)),
    q3_len=('content_len', lambda x: x.quantile(0.75)),
).round(0)
print(tab1_type)
tab1.to_csv(OUT/'tab1_cleaning.csv', index=False)
tab1_type.to_csv(OUT/'tab1_by_type.csv')

# ─────────────────────────────────────────────────────────
# 3. 기간 정렬 A, B
# ─────────────────────────────────────────────────────────
def filter_period_A(df):
    """두 판본 모두 2021-01-01 ~ 2024-10-09"""
    s, e = CFG['period_A']
    return df[(df['date'] >= s) & (df['date'] <= e)].copy()

def filter_period_B(df):
    """2013판: 2013-10-01~2017-06-30 / 2021판: 2021-01-01~2024-10-09"""
    s13, e13 = CFG['period_B_2013']
    s21, e21 = CFG['period_B_2021']
    a = df[(df['version']=='2013') & (df['date']>=s13) & (df['date']<=e13)]
    b = df[(df['version']=='2021') & (df['date']>=s21) & (df['date']<=e21)]
    return pd.concat([a,b])

align_A = filter_period_A(clean)
align_B = filter_period_B(clean)

print("\n[정렬 A: 달력 기간 일치, 2021-01-01~2024-10-09]")
align_A_tab = align_A.groupby(['version','type']).agg(
    N=('doc_id','count'), min_date=('date','min'), max_date=('date','max')).reset_index()
print(align_A_tab.to_string(index=False))

print("\n[정렬 B: 출간 후 경과 기간 일치, 각 45개월]")
print("  2013 기간에 포함된 사건: 2016-05-16 부커 국제상 발표")
align_B_tab = align_B.groupby(['version','type']).agg(
    N=('doc_id','count'), min_date=('date','min'), max_date=('date','max')).reset_index()
print(align_B_tab.to_string(index=False))
align_A_tab.to_csv(OUT/'tab2a_period_A_N.csv', index=False)
align_B_tab.to_csv(OUT/'tab2b_period_B_N.csv', index=False)

# ─────────────────────────────────────────────────────────
# 4. 어휘 집계 함수
# ─────────────────────────────────────────────────────────
def extract_yh_context(text, refs=YEONGHYE_REFS, window=CFG['window']):
    spans = []
    for ref in refs:
        for m in re.finditer(re.escape(ref), text):
            spans.append((max(0,m.start()-window), min(len(text), m.end()+window)))
    if not spans: return ''
    spans.sort()
    merged = [spans[0]]
    for s,e in spans[1:]:
        ls,le = merged[-1]
        if s<=le: merged[-1] = (ls, max(le,e))
        else: merged.append((s,e))
    return ' '.join(text[s:e] for s,e in merged)

def count_A(text):
    n = 0
    for w in VOCAB_A: n += text.count(w)
    temp = text
    for c in COMPOUND_主义: temp = temp.replace(c, '  ')
    n += temp.count('主义')
    return n

def count_B(text):
    return sum(text.count(w) for w in VOCAB_B)

def count_C(text):
    return sum(text.count(w) for w in VOCAB_C_EXCLUDED)

def prepare_df(df):
    df = df.copy()
    df['yh_ctx'] = df['content_s'].apply(extract_yh_context)
    df['has_yh'] = df['yh_ctx'].str.len() > 0
    # 전체 리뷰 집계
    df['total_A'] = df['content_s'].apply(count_A)
    df['total_B'] = df['content_s'].apply(count_B)
    df['total_C'] = df['content_s'].apply(count_C)
    # 영혜 주변 창 집계
    df['yh_A'] = df['yh_ctx'].apply(count_A)
    df['yh_B'] = df['yh_ctx'].apply(count_B)
    df['yh_C'] = df['yh_ctx'].apply(count_C)
    return df

align_A = prepare_df(align_A)
align_B = prepare_df(align_B)

# ─────────────────────────────────────────────────────────
# 5. 지표: 리뷰당 + 1,000자당 + 기대빈도 + 부트스트랩
# ─────────────────────────────────────────────────────────
def summarize(df, v, t):
    sub = df[(df['version']==v) & (df['type']==t)]
    N = len(sub)
    if N==0:
        return {'N':0}
    total_chars = int(sub['content_len'].sum())
    row = {'N': N, 'total_chars': total_chars, 'median_len': int(sub['content_len'].median())}
    for scope, prefix in [('total','total_'), ('yh','yh_')]:
        for ax in ['A','B','C']:
            col = f'{prefix}{ax}'
            total = int(sub[col].sum())
            per_rev = total/N if N else 0
            per_1000c = total/total_chars*1000 if total_chars else 0
            # 리뷰 중 등장 여부
            any_hits = (sub[col]>0).sum()
            pct = any_hits/N*100 if N else 0
            row[f'{scope}_{ax}_total'] = total
            row[f'{scope}_{ax}_per_rev'] = round(per_rev, 3)
            row[f'{scope}_{ax}_per_1000c'] = round(per_1000c, 3)
            row[f'{scope}_{ax}_reviews_with'] = f"{any_hits} ({pct:.1f}%)"
    # 영혜 주변 리뷰 수
    row['yh_mentions'] = int(sub['has_yh'].sum())
    return row

def bootstrap_ci(df_source, N_target, metric_col, n_iter=CFG['n_bootstrap']):
    """df_source에서 N_target만큼 무작위 표집. metric 중앙값과 95% 구간"""
    if len(df_source) < N_target: return None
    rng = np.random.default_rng(CFG['seed'])
    samples = []
    vals = df_source[metric_col].values
    L = len(vals)
    for _ in range(n_iter):
        idx = rng.choice(L, N_target, replace=False)
        samples.append(np.mean(vals[idx]))
    arr = np.array(samples)
    return {
        'median': round(np.median(arr),4),
        'ci_025': round(np.quantile(arr,0.025),4),
        'ci_975': round(np.quantile(arr,0.975),4),
    }

def expected_freq(df_source, N_target, hit_col):
    """2021 비율을 적용한 2013의 기대빈도"""
    if len(df_source)==0 or N_target==0: return None
    rate = df_source[hit_col].mean()
    return round(rate * N_target, 2)

def judge(obs_val, bs_ci, expected, obs_N):
    """같음 / 다름 / 판단 유보"""
    if expected is None: return '판단 유보 (N 부족)'
    if expected < 5: return '판단 유보 (기대빈도 <5)'
    if bs_ci is None: return '판단 유보 (부트스트랩 실패)'
    if obs_val >= bs_ci['ci_025'] and obs_val <= bs_ci['ci_975']:
        return '같음 (검출되지 않음)'
    return '다름'

def analyze_alignment(df_al, label):
    print(f"\n{'='*78}")
    print(f" 표 2. 어휘 지표 — {label}")
    print(f"{'='*78}")
    rows = []
    judgements = []
    for t in ['단평', '장평']:
        d13 = df_al[(df_al['version']=='2013') & (df_al['type']==t)]
        d21 = df_al[(df_al['version']=='2021') & (df_al['type']==t)]
        N13, N21 = len(d13), len(d21)
        print(f"\n ── {t} ── (2013 N={N13}, 2021 N={N21})")
        if N13 == 0 or N21 == 0:
            print("  (한 쪽 N=0, 분석 유보)")
            continue

        for ax_name, ax_label in [('A','A축: 이념·저항'), ('B','B축: 비움·몸·식물·주체화'), ('C','C축 참고: 병리·꿈')]:
            for scope_name, scope_label in [('total','리뷰 전체'), ('yh','영혜 주변 창')]:
                col_per_rev = f'{scope_name}_{ax_name}_per_rev'
                col_hits    = f'{scope_name}_{ax_name}'
                obs_13_per_rev = d13[col_hits].mean()
                obs_21_per_rev = d21[col_hits].mean()
                bs = bootstrap_ci(d21, N13, col_hits)
                # 기대빈도 (등장 여부)
                d13_hit = (d13[col_hits]>0).astype(int)
                d21_hit = (d21[col_hits]>0).astype(int)
                obs_13_any = d13_hit.sum()
                obs_21_any = d21_hit.sum()
                exp_13 = expected_freq(d21, N13, col_hits.replace('_total','_X')+'_hit') if False else round(d21_hit.mean()*N13, 2)

                verdict = judge(obs_13_per_rev, bs, exp_13, N13)

                print(f"  [{ax_label} · {scope_label}]")
                print(f"    2013 리뷰당 평균 = {obs_13_per_rev:.3f}  |  2021 리뷰당 평균 = {obs_21_per_rev:.3f}")
                if bs:
                    print(f"    2021→N={N13} 부트스트랩 중앙값 {bs['median']:.3f} (95% {bs['ci_025']:.3f}~{bs['ci_975']:.3f})")
                print(f"    2013 등장 리뷰 {obs_13_any}건 / 2021 비율 적용 기대 {exp_13}건  (관측 2021 등장 {obs_21_any}건)")
                print(f"    → 판정: {verdict}")
                rows.append({
                    'alignment': label, 'type': t, 'axis': ax_name, 'scope': scope_name,
                    'obs_2013_per_rev': obs_13_per_rev, 'obs_2021_per_rev': obs_21_per_rev,
                    'bs_median': bs['median'] if bs else None,
                    'bs_ci_025': bs['ci_025'] if bs else None,
                    'bs_ci_975': bs['ci_975'] if bs else None,
                    'obs_2013_any_hit': int(obs_13_any),
                    'exp_2013_any_hit': exp_13,
                    'obs_2021_any_hit': int(obs_21_any),
                    'verdict': verdict,
                })
                judgements.append({'alignment': label, 'type': t, 'axis': ax_name,
                                   'scope': scope_name, 'verdict': verdict})
    return rows, judgements

rows_A, judg_A = analyze_alignment(align_A, '정렬 A: 달력 일치')
rows_B, judg_B = analyze_alignment(align_B, '정렬 B: 출간 후 경과 일치')

pd.DataFrame(rows_A + rows_B).to_csv(OUT/'tab2_full_metrics.csv', index=False)

# ─────────────────────────────────────────────────────────
# 표 3: 번역 본문 기준선 (미실행 — 번역본 텍스트 세션에 없음)
# ─────────────────────────────────────────────────────────
print("\n" + "="*78)
print(" 표 3. 번역 본문 기준선")
print("="*78)
print("  미실행. 세 중국어 번역본 본문 텍스트가 세션에 확보되지 않음.")
print("  확보 후 v1.1에서 재계산 예정.")

# ─────────────────────────────────────────────────────────
# 표 4: 장평·단평 방향 일치
# ─────────────────────────────────────────────────────────
print("\n" + "="*78)
print(" 표 4. 장평·단평 방향 일치 여부")
print("="*78)
all_j = judg_A + judg_B
dfj = pd.DataFrame(all_j)
for ax in ['A','B','C']:
    for scope in ['total','yh']:
        for align in ['정렬 A: 달력 일치', '정렬 B: 출간 후 경과 일치']:
            sub = dfj[(dfj['axis']==ax) & (dfj['scope']==scope) & (dfj['alignment']==align)]
            dan = sub[sub['type']=='단평']['verdict'].iloc[0] if len(sub[sub['type']=='단평']) else '-'
            jang = sub[sub['type']=='장평']['verdict'].iloc[0] if len(sub[sub['type']=='장평']) else '-'
            same = '✓' if dan == jang else '✗'
            print(f"  {align[:15]:16s}  {ax}축  {scope:5s}  단평={dan:30s}  장평={jang:30s}  일치={same}")
dfj.to_csv(OUT/'tab4_direction.csv', index=False)

# ─────────────────────────────────────────────────────────
# CSV: 질적 코딩용 사례
# ─────────────────────────────────────────────────────────
# 영혜 지칭 포함 + A축 또는 B축 어휘 공출현 리뷰
qual_pool = []
for df_al, label in [(align_A, '정렬A'), (align_B, '정렬B')]:
    for v in ['2013','2021']:
        for t in ['단평','장평']:
            sub = df_al[(df_al['version']==v) & (df_al['type']==t) & (df_al['has_yh'])]
            sub = sub[(sub['yh_A']>0) | (sub['yh_B']>0)]
            for _, r in sub.iterrows():
                qual_pool.append({
                    'alignment': label, 'version': v, 'type': t,
                    'doc_id': r['doc_id'], 'date': r['date'], 'useful': r['useful'],
                    'rating': r['rating'], 'content_len': r['content_len'],
                    'yh_ctx': r['yh_ctx'],
                    'yh_A_count': r['yh_A'], 'yh_B_count': r['yh_B'], 'yh_C_count': r['yh_C'],
                    'A_dominant': r['yh_A'] > r['yh_B'],
                    'B_dominant': r['yh_B'] > r['yh_A'],
                    'content': r['content'],
                })
qual_df = pd.DataFrame(qual_pool).drop_duplicates(subset=['alignment','doc_id'])
qual_df.to_csv(OUT/'qualitative_pool.csv', index=False)
print(f"\n질적 코딩 풀: {len(qual_df)}건 (정렬 A·B 중복 가능) 저장")

# Config 복사
import shutil
shutil.copy(Path(__file__).parent/'config.yaml', OUT/'config.yaml')
shutil.copy(Path(__file__).parent/'vocab_v1.py', OUT/'vocab_v1.py')

print(f"\n{'='*78}")
print(f" 완료. 산출물 저장 디렉토리: {OUT}")
print(f"{'='*78}")
