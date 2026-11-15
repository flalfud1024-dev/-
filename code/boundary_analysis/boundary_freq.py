"""
경계 관련 어휘 빈도 매트릭스 분석
단평·장평 × 세 판본 × 7개 경계어 교차 분석
"""
import pandas as pd
import re
from pathlib import Path
from collections import Counter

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

# 경계 관련 어휘 (연구자 분석 + 추가 후보)
BOUNDARY_WORDS = {
    # 핵심 7개 (초고에서 언급)
    "境界": "경지·상태",
    "边界": "경계·가장자리",
    "界限": "한계·선",
    "疆界": "영토·국경",
    "雷池": "금기선(성어)",
    "另一个世界": "다른 세상",
    "另外一个世界": "다른 세상",
    "防线": "방어선",
    # 추가 가능성
    "存在边缘": "존재의 가장자리",
    "门槛": "문턱",
    "临界": "임계",
    "分水岭": "분수령",
    "跨越": "넘다(동사)",
    "越界": "선을 넘다",
    "边缘": "가장자리",
}

INDIVIDUALLY_ANALYZED = ["境界", "边界", "界限", "疆界", "雷池", "另一个世界", "另外一个世界", "防线"]

def count_occurrences(texts, word):
    """전체 텍스트에서 특정 어휘 출현 총 횟수와 포함 리뷰 수"""
    total_occ = 0
    reviews_with = 0
    for t in texts:
        t = str(t)
        c = t.count(word)
        if c > 0:
            total_occ += c
            reviews_with += 1
    return total_occ, reviews_with

def total_char_count(texts):
    """총 글자 수 (정규화용)"""
    return sum(len(str(t)) for t in texts)

print("="*78)
print(" 경계 관련 어휘 판본별 출현 빈도 매트릭스")
print("="*78)

for data_type, files in [("단평", comment_files), ("장평", review_files)]:
    print(f"\n{'#'*78}")
    print(f"# [{data_type}]")
    print(f"{'#'*78}")

    data = {}
    for v, p in files.items():
        df = pd.read_excel(p, sheet_name=0)
        texts = df['content'].fillna('').astype(str).tolist()
        total_chars = total_char_count(texts)
        data[v] = {
            'df': df,
            'texts': texts,
            'n_reviews': len(texts),
            'total_chars': total_chars,
        }
        print(f"\n{v}본: {len(texts)}건  /  총 {total_chars:,}자")

    # ─── 빈도 매트릭스 ───
    print(f"\n{'-'*78}")
    print(f"  [출현 총 횟수]      {'2013':>10}    {'2016':>10}    {'2021':>10}")
    print(f"{'-'*78}")

    freq_table = {}
    for word in INDIVIDUALLY_ANALYZED:
        row = {}
        print(f"  {word:<17}", end='')
        for v in ['2013', '2016', '2021']:
            occ, rev = count_occurrences(data[v]['texts'], word)
            row[v] = {'occ': occ, 'rev': rev}
            print(f"  {occ:>5} ({rev:>3}건)", end='')
        print()
        freq_table[word] = row

    # ─── 정규화된 빈도 (10만자당) ───
    print(f"\n{'-'*78}")
    print(f"  [10만자당 정규화]    {'2013':>10}    {'2016':>10}    {'2021':>10}")
    print(f"{'-'*78}")
    for word in INDIVIDUALLY_ANALYZED:
        print(f"  {word:<17}", end='')
        for v in ['2013', '2016', '2021']:
            occ = freq_table[word][v]['occ']
            chars = data[v]['total_chars']
            norm = (occ / chars) * 100000 if chars > 0 else 0
            print(f"  {norm:>10.2f}", end='')
        print()

    # ─── 리뷰 비율 (해당 어휘 포함 리뷰 / 전체 리뷰) ───
    print(f"\n{'-'*78}")
    print(f"  [포함 리뷰 비율 %]   {'2013':>10}    {'2016':>10}    {'2021':>10}")
    print(f"{'-'*78}")
    for word in INDIVIDUALLY_ANALYZED:
        print(f"  {word:<17}", end='')
        for v in ['2013', '2016', '2021']:
            rev = freq_table[word][v]['rev']
            total = data[v]['n_reviews']
            pct = (rev / total) * 100 if total > 0 else 0
            print(f"  {pct:>10.2f}", end='')
        print()

    # ─── 기타 경계 관련 어휘 추가 탐색 ───
    print(f"\n{'-'*78}")
    print(f"  [추가 경계 어휘]     {'2013':>10}    {'2016':>10}    {'2021':>10}")
    print(f"{'-'*78}")
    extra = ["存在边缘", "门槛", "临界", "分水岭", "跨越", "越界", "边缘"]
    for word in extra:
        print(f"  {word:<17}", end='')
        for v in ['2013', '2016', '2021']:
            occ, rev = count_occurrences(data[v]['texts'], word)
            print(f"  {occ:>5} ({rev:>3}건)", end='')
        print()
