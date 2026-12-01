"""
파일럿 v3.0 비교 분석 (옵션 C, 벡터화 부트스트랩)
리뷰 단위 합계를 미리 계산하여 10~100배 빠름.
"""
import pandas as pd
import numpy as np
from pathlib import Path
from math import sqrt

SEED = 42
rng = np.random.default_rng(SEED)
N_BOOT = 1000

OUT = Path("/home/user/-/data/title_analysis/pilot_v3")
full = pd.read_csv(OUT/'classified_full_v3.csv')
full['date'] = pd.to_datetime(full['date'], errors='coerce')
full['version'] = full['version'].astype(str)

# 지표 이진 플래그
full['is_rebel_inst'] = (full['category']=='저항_이념적_대상').astype(int)
full['is_rebel_pers'] = (full['category']=='저항_개인적_대상').astype(int)
full['is_rebel_total'] = full['is_rebel_inst'] + full['is_rebel_pers']
full['is_choice'] = (full['category']=='선택_주체성').astype(int)
full['is_path'] = (full['category']=='병리').astype(int)
full['is_ideo_axis'] = full['ideology_axis'].astype(int)

# 혼합 제외
pool = full[full['category'] != '혼합'].copy()

PA = (pd.Timestamp('2021-01-01'), pd.Timestamp('2024-10-09'))
PB13 = (pd.Timestamp('2013-10-01'), pd.Timestamp('2017-06-30'))

def align_A(df): return df[(df['date']>=PA[0])&(df['date']<=PA[1])].copy()
def align_B(df):
    a = df[(df['version']=='2013')&(df['date']>=PB13[0])&(df['date']<=PB13[1])]
    b = df[(df['version']=='2021')&(df['date']>=PA[0])&(df['date']<=PA[1])]
    return pd.concat([a,b]).copy()

def doc_agg(df):
    """리뷰별로 각 지표의 합계와 문장 수 미리 계산"""
    return df.groupby('doc_id').agg(
        n_sent=('sent_id','count'),
        n_rebel_inst=('is_rebel_inst','sum'),
        n_rebel_pers=('is_rebel_pers','sum'),
        n_rebel_total=('is_rebel_total','sum'),
        n_choice=('is_choice','sum'),
        n_path=('is_path','sum'),
        n_ideo_axis=('is_ideo_axis','sum'),
    )

def cluster_boot_diff(doc_a, doc_b, num_col, n_iter=N_BOOT):
    """리뷰 단위 부트스트랩, 비율 차이 (A - B)"""
    a_num = doc_a[num_col].values
    a_den = doc_a['n_sent'].values
    b_num = doc_b[num_col].values
    b_den = doc_b['n_sent'].values
    Na, Nb = len(a_num), len(b_num)
    if Na == 0 or Nb == 0: return (None, None, None)
    diffs = np.empty(n_iter)
    for k in range(n_iter):
        ia = rng.integers(0, Na, Na)
        ib = rng.integers(0, Nb, Nb)
        pa = a_num[ia].sum() / a_den[ia].sum() if a_den[ia].sum() else 0
        pb = b_num[ib].sum() / b_den[ib].sum() if b_den[ib].sum() else 0
        diffs[k] = pa - pb
    return float(np.median(diffs)), float(np.quantile(diffs, 0.025)), float(np.quantile(diffs, 0.975))

def cluster_boot_ratio_diff(doc_a, doc_b, ideo_col, choice_col, n_iter=N_BOOT):
    """이데올로기 축 비율 차이: ideo/(ideo+choice)"""
    a_i = doc_a[ideo_col].values; a_c = doc_a[choice_col].values
    b_i = doc_b[ideo_col].values; b_c = doc_b[choice_col].values
    Na, Nb = len(a_i), len(b_i)
    if Na == 0 or Nb == 0: return (None, None, None)
    diffs = []
    for _ in range(n_iter):
        ia = rng.integers(0, Na, Na)
        ib = rng.integers(0, Nb, Nb)
        sai = a_i[ia].sum(); sac = a_c[ia].sum()
        sbi = b_i[ib].sum(); sbc = b_c[ib].sum()
        ra = sai/(sai+sac) if (sai+sac)>0 else np.nan
        rb = sbi/(sbi+sbc) if (sbi+sbc)>0 else np.nan
        if not np.isnan(ra) and not np.isnan(rb):
            diffs.append(ra - rb)
    if not diffs: return (None, None, None)
    arr = np.array(diffs)
    return float(np.median(arr)), float(np.quantile(arr, 0.025)), float(np.quantile(arr, 0.975))

def judge(ci_lo, ci_hi, n13, n21, min_n=20):
    if n13 < min_n or n21 < min_n:
        return '판단 유보 (N<20)'
    if ci_lo is None:
        return '판단 유보'
    if ci_lo > 0 or ci_hi < 0:
        return '다름'
    return '차이 검출되지 않음'

def mde(p_est, N1, N2):
    """최소 검출 가능 차이 (power 0.80, α 0.05 양측 근사)"""
    se = sqrt(p_est*(1-p_est)*(1/N1 + 1/N2))
    return 2.8 * se

print("="*78)
print(" v3.0 비교 분석 (옵션 C, 자동 분류 결과만, 검증 미실시)")
print("="*78)

for align_fn, align_name in [(align_A, '정렬 A (달력 일치, 2021-01-01~2024-10-09)'),
                               (align_B, '정렬 B (출간 후 경과 각 45개월)')]:
    df_al = align_fn(pool)
    print(f"\n\n{'='*78}\n {align_name}\n{'='*78}")
    for t in ['단평', '장평']:
        a13 = df_al[(df_al['version']=='2013')&(df_al['type']==t)]
        a21 = df_al[(df_al['version']=='2021')&(df_al['type']==t)]
        N13_s, N21_s = len(a13), len(a21)  # 문장 수
        doc13 = doc_agg(a13); doc21 = doc_agg(a21)
        N13_d, N21_d = len(doc13), len(doc21)  # 리뷰 수
        print(f"\n ── {t} ── 리뷰 N: 2013={N13_d}, 2021={N21_d} / 문장 N: 2013={N13_s}, 2021={N21_s}")
        if N13_s == 0 or N21_s == 0:
            print("    (한 쪽 N=0, 유보)")
            continue

        # H1: 저항(이념적 대상) — 비율 = 문장 수 / 전체 문장 수
        p13 = a13['is_rebel_inst'].mean(); p21 = a21['is_rebel_inst'].mean()
        n13 = int(a13['is_rebel_inst'].sum()); n21 = int(a21['is_rebel_inst'].sum())
        ci = cluster_boot_diff(doc13, doc21, 'n_rebel_inst')
        v = judge(ci[1], ci[2], n13, n21)
        print(f"    H1 저항(이념적): 2013 {p13:.3f}({n13})  2021 {p21:.3f}({n21})  "
              f"차이 95% [{ci[1]:+.3f},{ci[2]:+.3f}]  판정: {v}")

        # H2: 선택(주체성)
        p13c = a13['is_choice'].mean(); p21c = a21['is_choice'].mean()
        n13c = int(a13['is_choice'].sum()); n21c = int(a21['is_choice'].sum())
        ci_c = cluster_boot_diff(doc13, doc21, 'n_choice')
        v_c = judge(ci_c[1], ci_c[2], n13c, n21c)
        print(f"    H2 선택(주체성): 2013 {p13c:.3f}({n13c})  2021 {p21c:.3f}({n21c})  "
              f"차이 95% [{ci_c[1]:+.3f},{ci_c[2]:+.3f}]  판정: {v_c}")

        # H3: 이데올로기 축 / (이데올로기 + 선택)
        i13 = int(a13['is_ideo_axis'].sum()); i21 = int(a21['is_ideo_axis'].sum())
        r13 = i13/(i13+n13c) if (i13+n13c)>0 else None
        r21 = i21/(i21+n21c) if (i21+n21c)>0 else None
        rd = cluster_boot_ratio_diff(doc13, doc21, 'n_ideo_axis', 'n_choice')
        if (i13+n13c)>=20 and (i21+n21c)>=20 and rd[0] is not None:
            v_i = '다름' if (rd[1] > 0 or rd[2] < 0) else '차이 검출되지 않음'
        else:
            v_i = '판단 유보 (분모 N<20)'
        if r13 is not None and r21 is not None and rd[0] is not None:
            print(f"    H3 이데올로기 축 비율: 2013 {r13:.3f} ({i13}/{i13+n13c})  "
                  f"2021 {r21:.3f} ({i21}/{i21+n21c})  "
                  f"차이 95% [{rd[1]:+.3f},{rd[2]:+.3f}]  판정: {v_i}")
        else:
            print(f"    H3 이데올로기 축: 판정: {v_i}")

        # 참고 지표
        p13rp = a13['is_rebel_pers'].mean(); p21rp = a21['is_rebel_pers'].mean()
        n13rp = int(a13['is_rebel_pers'].sum()); n21rp = int(a21['is_rebel_pers'].sum())
        ci_rp = cluster_boot_diff(doc13, doc21, 'n_rebel_pers')
        v_rp = judge(ci_rp[1], ci_rp[2], n13rp, n21rp)
        print(f"    참고 저항(개인적): 2013 {p13rp:.3f}({n13rp})  2021 {p21rp:.3f}({n21rp})  "
              f"차이 95% [{ci_rp[1]:+.3f},{ci_rp[2]:+.3f}]  판정: {v_rp}")

        p13rt = a13['is_rebel_total'].mean(); p21rt = a21['is_rebel_total'].mean()
        n13rt = int(a13['is_rebel_total'].sum()); n21rt = int(a21['is_rebel_total'].sum())
        ci_rt = cluster_boot_diff(doc13, doc21, 'n_rebel_total')
        v_rt = judge(ci_rt[1], ci_rt[2], n13rt, n21rt)
        print(f"    참고 저항 전체:    2013 {p13rt:.3f}({n13rt})  2021 {p21rt:.3f}({n21rt})  "
              f"차이 95% [{ci_rt[1]:+.3f},{ci_rt[2]:+.3f}]  판정: {v_rt}")

        # MDE
        m_h1 = mde(p21, N13_s, N21_s)
        m_h2 = mde(p21c, N13_s, N21_s)
        print(f"    MDE: H1 ≈ ±{m_h1:.3f}, H2 ≈ ±{m_h2:.3f}")

print("\n완료.")
