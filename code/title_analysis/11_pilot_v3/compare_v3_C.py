"""
파일럿 v3.0 비교 분석 (옵션 C: 검증 미실시, 자동 분류만)
사용자 2026-12-02 선택: 교수님 미팅용 파일럿, 검증 생략.
보고서에 '검증 미실시' 투명하게 명시.
"""
import pandas as pd
import numpy as np
from pathlib import Path

SEED = 42
rng = np.random.default_rng(SEED)
N_BOOT = 1000

OUT = Path("/home/user/-/data/title_analysis/pilot_v3")
full = pd.read_csv(OUT/'classified_full_v3.csv')
full['date'] = pd.to_datetime(full['date'], errors='coerce')
full['version'] = full['version'].astype(str)

# 정렬 A: 두 판본 모두 2021-01-01 ~ 2024-10-09
PA = (pd.Timestamp('2021-01-01'), pd.Timestamp('2024-10-09'))
# 정렬 B: 2013 2013-10-01~2017-06-30, 2021 2021-01-01~2024-10-09
PB13 = (pd.Timestamp('2013-10-01'), pd.Timestamp('2017-06-30'))

def align_A(df): return df[(df['date']>=PA[0])&(df['date']<=PA[1])]
def align_B(df):
    a = df[(df['version']=='2013')&(df['date']>=PB13[0])&(df['date']<=PB13[1])]
    b = df[(df['version']=='2021')&(df['date']>=PA[0])&(df['date']<=PA[1])]
    return pd.concat([a,b])

# 혼합 문장은 지표 집계에서 제외
analysis_pool = full[full['category'] != '혼합'].copy()

def summarize(df, label):
    rows = []
    for v in ['2013','2021']:
        for t in ['단평','장평']:
            sub = df[(df['version']==v)&(df['type']==t)]
            N = len(sub)
            if N == 0: continue
            n_rebel_inst = (sub['category']=='저항_이념적_대상').sum()
            n_rebel_pers = (sub['category']=='저항_개인적_대상').sum()
            n_rebel_both = int(sub['rebel_both'].sum())
            n_choice = (sub['category']=='선택_주체성').sum()
            n_path = (sub['category']=='병리').sum()
            n_other = (sub['category']=='기타').sum()
            n_ideo_axis = int(sub['ideology_axis'].sum())
            rows.append({
                'alignment': label, 'version': v, 'type': t, 'N': N,
                'n_rebel_inst': int(n_rebel_inst),
                'n_rebel_pers': int(n_rebel_pers),
                'n_rebel_both_subset': n_rebel_both,
                'n_choice': int(n_choice),
                'n_path': int(n_path),
                'n_other': int(n_other),
                'n_ideo_axis': n_ideo_axis,
                'pct_rebel_inst': n_rebel_inst/N,
                'pct_rebel_pers': n_rebel_pers/N,
                'pct_rebel_total': (n_rebel_inst+n_rebel_pers)/N,
                'pct_choice': n_choice/N,
                'pct_path': n_path/N,
                'ratio_ideo_axis': n_ideo_axis/(n_ideo_axis + n_choice) if (n_ideo_axis+n_choice)>0 else None,
            })
    return pd.DataFrame(rows)

A = align_A(analysis_pool)
B = align_B(analysis_pool)

print("="*78)
print(" 정렬 A 집계")
print("="*78)
sA = summarize(A, 'A')
print(sA.round(3).to_string(index=False))

print("\n" + "="*78)
print(" 정렬 B 집계")
print("="*78)
sB = summarize(B, 'B')
print(sB.round(3).to_string(index=False))

# 리뷰 단위 군집 부트스트랩: 리뷰를 단위로 재추출
def cluster_bootstrap_ratio_diff(df_a, df_b, col, n_iter=N_BOOT):
    """두 판본 비율 차이의 군집 부트스트랩 95% 구간.
    col: 이진 지표 (여기서는 각 범주 flag)
    """
    docs_a = df_a['doc_id'].unique()
    docs_b = df_b['doc_id'].unique()
    diffs = []
    for _ in range(n_iter):
        samp_a = rng.choice(docs_a, len(docs_a), replace=True)
        samp_b = rng.choice(docs_b, len(docs_b), replace=True)
        sub_a = pd.concat([df_a[df_a['doc_id']==d] for d in samp_a])
        sub_b = pd.concat([df_b[df_b['doc_id']==d] for d in samp_b])
        pa = sub_a[col].mean() if len(sub_a) else 0
        pb = sub_b[col].mean() if len(sub_b) else 0
        diffs.append(pa - pb)
    arr = np.array(diffs)
    return float(np.median(arr)), float(np.quantile(arr, 0.025)), float(np.quantile(arr, 0.975))

def ratio_diff_bootstrap(df_a, df_b, ideo_col, choice_col, n_iter=N_BOOT):
    """이데올로기 축 비율 차이의 부트스트랩"""
    docs_a = df_a['doc_id'].unique()
    docs_b = df_b['doc_id'].unique()
    diffs = []
    for _ in range(n_iter):
        samp_a = rng.choice(docs_a, len(docs_a), replace=True)
        samp_b = rng.choice(docs_b, len(docs_b), replace=True)
        sa = pd.concat([df_a[df_a['doc_id']==d] for d in samp_a])
        sb = pd.concat([df_b[df_b['doc_id']==d] for d in samp_b])
        na_i = sa[ideo_col].sum(); na_c = sa[choice_col].sum()
        nb_i = sb[ideo_col].sum(); nb_c = sb[choice_col].sum()
        ra = na_i/(na_i+na_c) if (na_i+na_c)>0 else np.nan
        rb = nb_i/(nb_i+nb_c) if (nb_i+nb_c)>0 else np.nan
        if not np.isnan(ra) and not np.isnan(rb):
            diffs.append(ra - rb)
    if not diffs: return None, None, None
    arr = np.array(diffs)
    return float(np.median(arr)), float(np.quantile(arr, 0.025)), float(np.quantile(arr, 0.975))

# 플래그 열 추가 (분류 기반 이진)
for df_ in [A, B]:
    df_['is_rebel_inst'] = (df_['category']=='저항_이념적_대상').astype(int)
    df_['is_rebel_pers'] = (df_['category']=='저항_개인적_대상').astype(int)
    df_['is_rebel_total'] = df_['is_rebel_inst'] + df_['is_rebel_pers']
    df_['is_choice'] = (df_['category']=='선택_주체성').astype(int)
    df_['is_path'] = (df_['category']=='병리').astype(int)
    df_['is_ideo_axis'] = df_['ideology_axis'].astype(int)

print("\n" + "="*78)
print(" 가설 판정 (정렬 A) — 비율 차이 95% 군집 부트스트랩")
print("="*78)

def judge(ci_lo, ci_hi, stratum_n_13, stratum_n_21, min_n=20):
    if stratum_n_13 < min_n or stratum_n_21 < min_n:
        return '판단 유보 (N<20)'
    if ci_lo is None:
        return '판단 유보'
    if ci_lo > 0 or ci_hi < 0:
        return '다름'
    return '차이 검출되지 않음'

results = []
for t in ['단평','장평']:
    a13 = A[(A['version']=='2013')&(A['type']==t)]
    a21 = A[(A['version']=='2021')&(A['type']==t)]
    N13, N21 = len(a13), len(a21)
    print(f"\n── 정렬 A {t} (2013 N={N13}, 2021 N={N21}) ──")
    # H1: 저항(이데올로기) 2013 > 2021
    # 저항(이데올로기) = 저항_이념적_대상 (사용자 v3 설계)
    ci = cluster_bootstrap_ratio_diff(a13, a21, 'is_rebel_inst')
    n13 = int(a13['is_rebel_inst'].sum()); n21 = int(a21['is_rebel_inst'].sum())
    v = judge(ci[1], ci[2], n13, n21)
    print(f"  H1 저항(이념적 대상): 2013 비율 {a13['is_rebel_inst'].mean():.3f} ({n13}), "
          f"2021 비율 {a21['is_rebel_inst'].mean():.3f} ({n21})")
    print(f"      차이 95% [{ci[1]:+.3f}, {ci[2]:+.3f}]  판정: {v}")
    results.append(('A', t, 'H1 저항(이념적)', n13, n21, ci, v))

    # H2: 선택(주체성) 2021 > 2013
    ci = cluster_bootstrap_ratio_diff(a13, a21, 'is_choice')
    n13 = int(a13['is_choice'].sum()); n21 = int(a21['is_choice'].sum())
    v = judge(ci[1], ci[2], n13, n21)
    print(f"  H2 선택(주체성): 2013 비율 {a13['is_choice'].mean():.3f} ({n13}), "
          f"2021 비율 {a21['is_choice'].mean():.3f} ({n21})")
    print(f"      차이 95% [{ci[1]:+.3f}, {ci[2]:+.3f}]  판정: {v}")
    results.append(('A', t, 'H2 선택(주체성)', n13, n21, ci, v))

    # H3: 이데올로기 축 / (이데올로기 + 선택)
    rd = ratio_diff_bootstrap(a13, a21, 'is_ideo_axis', 'is_choice')
    i13 = int(a13['is_ideo_axis'].sum()); i21 = int(a21['is_ideo_axis'].sum())
    c13 = int(a13['is_choice'].sum()); c21 = int(a21['is_choice'].sum())
    r13 = i13/(i13+c13) if (i13+c13)>0 else None
    r21 = i21/(i21+c21) if (i21+c21)>0 else None
    if r13 is not None and r21 is not None and (i13+c13)>=20 and (i21+c21)>=20:
        v = '다름' if (rd[1] > 0 or rd[2] < 0) else '차이 검출되지 않음'
    else:
        v = '판단 유보 (N<20)'
    print(f"  H3 이데올로기 축 비율: 2013 {r13:.3f} (ideo {i13}/choice {c13}), "
          f"2021 {r21:.3f} (ideo {i21}/choice {c21})")
    if rd[0] is not None:
        print(f"      차이 95% [{rd[1]:+.3f}, {rd[2]:+.3f}]  판정: {v}")
    else:
        print(f"      판정: {v}")
    results.append(('A', t, 'H3 이데올로기 축', (i13,c13), (i21,c21), rd, v))

# 참고: 저항(개인적 대상), 저항 전체도 같은 방식
print("\n── 참고: 저항(개인적 대상)과 저항 전체 ──")
for t in ['단평','장평']:
    a13 = A[(A['version']=='2013')&(A['type']==t)]
    a21 = A[(A['version']=='2021')&(A['type']==t)]
    print(f"\n{t}:")
    for col, label in [('is_rebel_pers','저항(개인적)'), ('is_rebel_total','저항 전체')]:
        ci = cluster_bootstrap_ratio_diff(a13, a21, col)
        n13 = int(a13[col].sum()); n21 = int(a21[col].sum())
        v = judge(ci[1], ci[2], n13, n21)
        print(f"  {label}: 2013 {a13[col].mean():.3f}({n13}), 2021 {a21[col].mean():.3f}({n21})  "
              f"차이 95% [{ci[1]:+.3f},{ci[2]:+.3f}]  {v}")

# ─── MDE (최소 검출 가능 차이) 간이 추정 ───
# 비율 p, N 소표본 조건에서 power=0.80 알파=0.05 양측 Fisher 근사
# MDE_abs ≈ 2.8 * sqrt(p(1-p)/N_min) (대략)
from math import sqrt
print("\n" + "="*78)
print(" MDE (최소 검출 가능 차이, 비율, 양측 α=0.05 power=0.80 근사)")
print("="*78)
for t in ['단평','장평']:
    a13 = A[(A['version']=='2013')&(A['type']==t)]
    a21 = A[(A['version']=='2021')&(A['type']==t)]
    N13, N21 = len(a13), len(a21)
    if N13==0 or N21==0: continue
    p21_ri = a21['is_rebel_inst'].mean()
    p21_c = a21['is_choice'].mean()
    for p_est, label in [(p21_ri, 'H1 저항(이념적)'), (p21_c, 'H2 선택(주체성)')]:
        se = sqrt(p_est*(1-p_est)*(1/N13 + 1/N21))
        mde = 2.8 * se
        print(f"  정렬 A {t} {label}: p21≈{p_est:.3f}, MDE≈{mde:.3f} (절대 비율)")

# 저장
sA.to_csv(OUT/'tab_summary_A.csv', index=False)
sB.to_csv(OUT/'tab_summary_B.csv', index=False)
pd.DataFrame(results, columns=['alignment','type','hypothesis','n_or_a','n_or_b','ci','verdict']).to_csv(OUT/'hypothesis_verdicts.csv', index=False)

print(f"\n저장 완료: {OUT}/tab_summary_A.csv, tab_summary_B.csv, hypothesis_verdicts.csv")
