"""
0단계 보조: 원작·번역본 텍스트 정리

입력: data/texts/raw/ 4 파일
출력: data/texts/processed/
  - texts_master.csv        통합 메타 (label, edition, translator, 문자수, 장 수)
  - texts_master.md         사람 열람용 요약
  - 전체본문_<label>.txt    메타 헤더 제거한 순수 본문
  - by_chapter/<label>_<순서>_<장이름>.txt  장별 분리

원칙:
- raw/는 수정하지 않는다.
- '### '로 시작하는 줄을 장 경계로 삼는다.
- 상단 '#' 헤더와 그 아래 메타 설명 블록(첫 '### ' 전까지)은 제거한다.
- [p.N], 머리글 잔여 등은 raw에 남은 그대로 유지 (전처리 단계에서 처리).
"""
import re
from pathlib import Path
import pandas as pd

RAW = Path("/home/user/-/data/texts/raw")
OUT = Path("/home/user/-/data/texts/processed")
OUT.mkdir(parents=True, exist_ok=True)
(OUT/'by_chapter').mkdir(exist_ok=True)

FILES = [
    # (label, filename, edition, translator, lang, year)
    ('원작_2007',      '원작_2007_채식주의자.txt',     'original', '',             'ko', 2007),
    ('2013_素食主义者', '2013_素食主义者_천일.txt',      '2013',     '千日 (천일)',    'zh-CN', 2013),
    ('2016_素食者',    '2016_素食者_천일_臺北.txt',     '2016',     '千日 (천일)',    'zh-TW', 2016),
    ('2021_素食者',    '2021_素食者_후추통.txt',        '2021',     '胡椒筒 (후추통)', 'zh-CN', 2021),
]

def split_chapters(text):
    """'### ' 로 시작하는 줄로 장 구분. 첫 '### ' 이전 영역은 메타로 보고 drop."""
    lines = text.split('\n')
    chapters = []
    cur_title = None
    cur_lines = []
    for ln in lines:
        m = re.match(r'^#{2,}\s+(.+?)\s*$', ln)
        if m and ln.startswith('### '):
            if cur_title is not None:
                chapters.append((cur_title, '\n'.join(cur_lines).strip()))
            cur_title = m.group(1).strip()
            cur_lines = []
        else:
            if cur_title is not None:
                cur_lines.append(ln)
    if cur_title is not None:
        chapters.append((cur_title, '\n'.join(cur_lines).strip()))
    return chapters

def safe_filename(s):
    return re.sub(r'[\\/:*?"<>|]', '_', s).strip()

rows = []
for label, fname, edition, translator, lang, year in FILES:
    fp = RAW / fname
    text = fp.read_text(encoding='utf-8')
    chapters = split_chapters(text)

    # 순수 본문 전체 (장 본문만 이어 붙임, 각 장 제목 1줄 유지)
    body_lines = []
    for ch_title, ch_body in chapters:
        body_lines.append(f"=== {ch_title} ===")
        body_lines.append(ch_body)
        body_lines.append('')
    body_text = '\n'.join(body_lines).strip() + '\n'
    body_path = OUT / f"전체본문_{label}.txt"
    body_path.write_text(body_text, encoding='utf-8')

    # 장별 분리 저장
    chapter_meta = []
    for i, (ch_title, ch_body) in enumerate(chapters, 1):
        ch_fname = f"{label}_{i}_{safe_filename(ch_title)}.txt"
        (OUT/'by_chapter'/ch_fname).write_text(ch_body + '\n', encoding='utf-8')
        chapter_meta.append({
            'order': i,
            'chapter_title': ch_title,
            'n_chars': len(ch_body),
            'file': f"by_chapter/{ch_fname}",
        })

    rows.append({
        'label':      label,
        'edition':    edition,
        'translator': translator,
        'lang':       lang,
        'year':       year,
        'source_raw': f"raw/{fname}",
        'body_file':  f"전체본문_{label}.txt",
        'total_chars_raw':  len(text),
        'total_chars_body': len(body_text),
        'n_chapters':  len(chapters),
        'chapters':   ' | '.join(f"{c['order']}.{c['chapter_title']}({c['n_chars']:,}자)" for c in chapter_meta),
    })

master = pd.DataFrame(rows)
master.to_csv(OUT/'texts_master.csv', index=False, encoding='utf-8-sig')

# texts_master.md
md = ["# 원작·번역본 texts_master"]
md.append("")
md.append("| label | edition | translator | lang | year | 본문 문자수 | 장 수 |")
md.append("|---|---|---|---|---|---|---|")
for r in rows:
    md.append(f"| {r['label']} | {r['edition']} | {r['translator']} | {r['lang']} | {r['year']} | {r['total_chars_body']:,} | {r['n_chapters']} |")
md.append("")
md.append("## 장별 구조")
for r in rows:
    md.append(f"\n### {r['label']}  (`{r['body_file']}`)")
    for part in r['chapters'].split(' | '):
        md.append(f"- {part}")
md.append("")
md.append("## 산출물 구조")
md.append("```")
md.append("data/texts/")
md.append("├── raw/                                   원본 4개 (수정 금지)")
md.append("├── processed/")
md.append("│   ├── texts_master.csv / .md             본 파일")
md.append("│   ├── 전체본문_원작_2007.txt             메타 제거한 순수 본문")
md.append("│   ├── 전체본문_2013_素食主义者.txt")
md.append("│   ├── 전체본문_2016_素食者.txt")
md.append("│   ├── 전체본문_2021_素食者.txt")
md.append("│   └── by_chapter/                        장별 분리 파일 (분석용)")
md.append("```")
md.append("")
md.append("## 분석에서의 활용 (예정)")
md.append("1. **번역본 기준선 어휘 빈도**: 각 판본 본문에서 분석 범주 어휘 1만 자당 빈도를 구해, 리뷰 어휘 빈도와 비교한다. (번역가 어휘 선호가 리뷰에 전이되는지 통제)")
md.append("2. **본문 인용 식별**: 리뷰 본문 중 번역본과 **15자 이상 일치** 구간을 찾아 리뷰어 자신의 어휘 집계에서 뺀다.")
md.append("3. **원작-번역본 대조**: 특정 어휘·구절(예: '경계', '선택')이 원작에서 세 판본으로 어떻게 번역됐는지 대조.")
md.append("4. **장별 분석**: 세 부(채식주의자/몽고반점/나무불꽃)의 서술 성격이 달라 장별로 비교 가능.")

(OUT/'texts_master.md').write_text('\n'.join(md), encoding='utf-8')

print("="*78)
print(" 원작·번역본 텍스트 정리 완료")
print("="*78)
print()
print(master[['label','edition','translator','total_chars_body','n_chapters']].to_string(index=False))
print()
print(f"저장: {OUT}/")
print(f"  - texts_master.csv / .md")
print(f"  - 전체본문_*.txt (4 파일)")
print(f"  - by_chapter/ (장별 분리)")
