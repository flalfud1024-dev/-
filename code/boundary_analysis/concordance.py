"""
경계 관련 어휘 콘코던스 분석
각 어휘의 맥락, 공출현 인물·동사, 의미 유형 분류
"""
import pandas as pd
import re
from pathlib import Path
from collections import Counter

UPLOAD_DIR = Path("/root/.claude/uploads/b7778a8c-4fe2-5365-bdb4-309a2df25733")

# 장평 (가장 분석 가치 높음 - 전체 pool)
df = pd.read_excel(UPLOAD_DIR / "e63edcdf-douban_review_______2013.xlsx", sheet_name=0)
texts = df['content'].fillna('').astype(str).tolist()

# 분석할 어휘 (빈도순)
KEYWORDS = ['边缘', '界限', '边界', '跨越', '防线', '疆界', '越界', '境界', '门槛', '另一个世界', '临界']

# 인물명 (중국어 번역에서 자주 쓰이는 호칭)
CHARACTERS = {
    '영혜': ['英惠', '英慧', '英恵', '妹妹', '女主'],
    '형부': ['姐夫', '姊夫', '姐姐的丈夫'],
    '인혜': ['仁惠', '仁慧', '姐姐'],
    '남편': ['丈夫', '先生'],
    '아버지': ['父亲', '爸爸', '父'],
}

# 의미 유형 판정용 공출현 어휘
MEANING_MARKERS = {
    '경지(정신적 상태)': ['精神', '心灵', '觉悟', '境地', '到达', '达到', '超越', '顿悟', '禅', '佛', '智慧', '清醒'],
    '한계·선(물리적)': ['无法', '不能', '极限', '极度', '界限之外', '突破', '超过'],
    '금기(윤리·사회)': ['不该', '禁忌', '道德', '伦理', '规矩', '规范', '压抑'],
    '영토·공간(이동)': ['跨越', '穿越', '越过', '走过', '跨过', '翻越', '进入', '离开'],
    '죽음·다른세상': ['死亡', '离世', '走了', '去了', '彼岸', '另一个', '幽冥'],
    '방어·보호': ['保护', '防御', '守护', '守住', '崩溃', '瓦解', '失守'],
    '변연·주변(Lotman)': ['外部', '外面', '外围', '周边', '边缘人', '局外', '疏离'],
}

def extract_context(text, keyword, before=25, after=25):
    """특정 어휘 주변 ±N 글자 추출"""
    results = []
    idx = 0
    while True:
        pos = text.find(keyword, idx)
        if pos == -1:
            break
        start = max(0, pos - before)
        end = min(len(text), pos + len(keyword) + after)
        context = text[start:end].replace('\n', ' ')
        # 키워드 위치 marker
        kw_start = pos - start
        marked = context[:kw_start] + '〔' + keyword + '〕' + context[kw_start+len(keyword):]
        results.append(marked)
        idx = pos + len(keyword)
    return results

print("="*78)
print(" 경계 관련 어휘 콘코던스 분석 (장평 2,296편 전체)")
print("="*78)

for keyword in KEYWORDS:
    all_contexts = []
    for t in texts:
        ctxs = extract_context(t, keyword)
        all_contexts.extend(ctxs)

    if not all_contexts:
        continue

    print(f"\n{'#'*78}")
    print(f"# [{keyword}] 총 {len(all_contexts)}회 출현")
    print(f"{'#'*78}")

    # 공출현 인물 집계
    char_counts = Counter()
    for ctx in all_contexts:
        for char_name, aliases in CHARACTERS.items():
            for alias in aliases:
                if alias in ctx:
                    char_counts[char_name] += 1
                    break

    # 의미 유형 공출현
    meaning_counts = Counter()
    for ctx in all_contexts:
        for meaning, markers in MEANING_MARKERS.items():
            for mk in markers:
                if mk in ctx:
                    meaning_counts[meaning] += 1
                    break

    print(f"\n  ▸ 공출현 인물:")
    if char_counts:
        total = sum(char_counts.values())
        for c, n in char_counts.most_common():
            print(f"      {c:<8} {n}회 ({n/len(all_contexts)*100:5.1f}%)")
    else:
        print(f"      (인물 언급 없음)")

    print(f"\n  ▸ 의미 유형 (공출현 마커):")
    if meaning_counts:
        for m, n in meaning_counts.most_common():
            print(f"      {m:<20} {n}회 ({n/len(all_contexts)*100:5.1f}%)")
    else:
        print(f"      (의미 마커 없음)")

    # 샘플 콘텍스트 (최대 8개)
    print(f"\n  ▸ 실제 맥락 (최대 8개 샘플):")
    sample_n = min(8, len(all_contexts))
    for i, ctx in enumerate(all_contexts[:sample_n], 1):
        print(f"    [{i}] ...{ctx}...")
