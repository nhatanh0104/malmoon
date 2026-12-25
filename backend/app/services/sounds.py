"""How written Korean is actually said: the Standard Pronunciation rules (표준 발음법) applied within one spaced word.

Rules cover what spelling predicts. Compounds and Sino-Korean words that tense or gain a ㄴ unpredictably (여권 [여꿘], 서울역 [서울력])
are respelled from a word list first, so an unlisted one comes out untensed. Sound changes across spaces aren't handled.
"""

import re
from dataclasses import dataclass

from app.services.speech import CHO, JONG, JUNG

STOP = {**dict.fromkeys("ㄱㄲㅋㄳㄺ", "ㄱ"), **dict.fromkeys("ㄷㅅㅆㅈㅊㅌㅎ", "ㄷ"), **dict.fromkeys("ㅂㅍㅄㄿ", "ㅂ")}
CODA = {**STOP, "ㄵ": "ㄴ", "ㄶ": "ㄴ", "ㄼ": "ㄹ", "ㄽ": "ㄹ", "ㄾ": "ㄹ", "ㅀ": "ㄹ", "ㄻ": "ㅁ"}
SPLIT = {"ㄳ": "ㄱㅅ", "ㄵ": "ㄴㅈ", "ㄶ": "ㄴㅎ", "ㄺ": "ㄹㄱ", "ㄻ": "ㄹㅁ", "ㄼ": "ㄹㅂ", "ㄽ": "ㄹㅅ", "ㄾ": "ㄹㅌ", "ㄿ": "ㄹㅍ", "ㅀ": "ㄹㅎ", "ㅄ": "ㅂㅅ"}
TENSE = dict(zip("ㄱㄷㅂㅅㅈ", "ㄲㄸㅃㅆㅉ"))
PUFF = {"ㄱ": "ㅋ", "ㄷ": "ㅌ", "ㅂ": "ㅍ", "ㅈ": "ㅊ"}
NASAL = {"ㄱ": "ㅇ", "ㄷ": "ㄴ", "ㅂ": "ㅁ"}

# Written → respelled so that the ordinary rules then give the right sound, particles included.
_TENSED = """
여권 여꿘|사건 사껀|조건 조껀|인기 인끼|한자 한짜|문자 문짜|글자 글짜|문법 문뻡|헌법 헌뻡|성격 성껵|인격 인껵|평가 평까|물가 물까|대가 대까|치과 치꽈
내과 내꽈|외과 외꽈|안과 안꽈|장점 장쩜|단점 단쩜|발전 발쩐|결정 결쩡|결석 결썩|출장 출짱|출석 출썩|출신 출씬|일주일 일쭈일|일정 일쩡|일상 일쌍|일시 일씨
활동 활똥|갈등 갈뜽|갈증 갈쯩|갈색 갈쌕|발동 발똥|발달 발딸|발생 발쌩|절도 절또|절대 절때|말살 말쌀|불소 불쏘|실수 실쑤|실제 실쩨|물질 물찔|질서 질써
열심 열씸|열정 열쩡|철저 철쩌|철도 철또|설득 설뜩|솔직 솔찍|필수 필쑤|월세 월쎄|칠십 칠씹|팔십 팔씹|몰상식 몰쌍식|불세출 불쎄출|싫증 실쯩
손가락 손까락|발가락 발까락|눈사람 눈싸람|손바닥 손빠닥|발바닥 발빠닥|방바닥 방빠닥|손수건 손쑤건|손재주 손째주|물고기 물꼬기|길거리 길꺼리|술집 술찝
술잔 술짠|용돈 용똔|산길 산낄|눈길 눈낄|밤길 밤낄|길가 길까|강가 강까|산새 산쌔|굴속 굴쏙|비빔밥 비빔빱|아침밥 아침빱|점심밥 점심빱|저녁밥 저녁빱
눈동자 눈똥자|문고리 문꼬리|신바람 신빠람|물동이 물똥이|바람결 바람껼|그믐달 그믐딸|보름달 보름딸|초승달 초승딸|등불 등뿔|창살 창쌀|강줄기 강쭐기
줄넘기 줄넘끼|성과 성꽈|눈빛 눈삧|말버릇 말뻐릇
"""
_ADDED = """
꽃잎 꼰닢|깻잎 깬닢|나뭇잎 나문닢|베갯잇 베갠닛|십육 심뉵|서울역 서울력|철역 철력|강남역 강남녁|부산역 부산녁|시청역 시청녁|잠실역 잠실력|한여름 한녀름
담요 담뇨|색연필 생년필|식용유 시굥뉴|휘발유 휘발류|알약 알략|물약 물략|두통약 두통냑|내복약 내봉냑|영업용 영엄뇽|볼일 볼릴|들일 들릴|집안일 지반닐
웬일 웬닐|막일 망닐|맨입 맨닙|솔잎 솔맆|솜이불 솜니불|홑이불 혼니불|신여성 신녀성|남존여비 남존녀비|국민윤리 궁민뉼리|설익 설릭|물엿 물렷|콩엿 콩녓
눈요기 눈뇨기|직행열차 지캥녈차|늑막염 능망념|불여우 불려우|삯일 상닐|뒷윷 뒨뉻|콩잎 콩닢|별일 별릴|안읽 안닑
"""
_OTHER = """
맛있 마싰|멋있 머싰|맛없 마덦|멋없 머덦|첫인상 처딘상|겉옷 거돗|헛웃 허둣|몇월 며둴|웃어른 우더른|값어치 가버치|값있 가빘|젖어미 저더미
의견란 의견난|임진란 임진난|생산량 생산냥|결단력 결딴녁|판단력 판단녁|공권력 공꿘녁|동원령 동원녕|상견례 상견녜|횡단로 횡단노|등산로 등산노|이원론 이원논|입원료 이붠뇨|구근류 구근뉴
넓죽 넙쭉|넓둥글 넙뚱글
대가족 대가족|한자리 한자리|한자루 한자루|동안과 동안과
"""


def _pairs(block: str) -> dict[str, str]:
    return dict(p.split() for p in re.split(r"[|\n]", block.strip()))


_TENSED_MAP, _ADDED_MAP, _OTHER_MAP = _pairs(_TENSED), _pairs(_ADDED), _pairs(_OTHER)
# The last line of _OTHER lists words that merely contain a listed one, mapped to themselves.
LEXICON = _TENSED_MAP | _ADDED_MAP | _OTHER_MAP
# 가 and 과 are also particles, so entries ending in them only count at the start of a word: 대가 [대까] but 상대가 [상대가].
_LEXICON_RE = re.compile("|".join(("(?<![가-힣])" if w[-1] in "가과" else "") + w for w in sorted(LEXICON, key=len, reverse=True)))

# Endings after a future -ㄹ tense (할게요, 갈지), but not after stems that simply end in ㄹ (알지, 놀게).
_FUTURE = re.compile(r"(?:[을할갈볼줄올될쓸])(?=(?:게|게요|걸|걸요|지|지도|지라도|지언정|수록|진대|세라|밖에|거야|거예요|거에요|건데|거)(?![가-힣]))")
# These endings only ever follow a future -ㄹ, whatever the stem (만들게요, 알게요).
_PROMISE = re.compile(r"(?<=[가-힣])(?:게요|거야|거예요|거에요|겁니다|거니까)$")
# Stems in ㄴ/ㅁ tense their endings. Forms that are also ordinary nouns (신고, 참고, 감지) are left alone.
_STEMS = re.compile(r"^(?:껴안|더듬|남|넘|담|숨|심|감|참|신|삼)(?=(?:다|고|지|던|습니다|습니까)$)")
_STEM_NOUNS = {"신고", "참고", "감지", "심지", "담지", "감고"}
_VERB_LG = "읽맑밝늙굵긁묽붉갉얽"  # ㄺ sounds as ㄹ before ㄱ in these verbs (읽고 [일꼬]) but not in nouns (닭과 [닥꽈])


@dataclass
class Change:
    """One sound change at the boundary between syllables `left` and `right` (equal for a change inside one syllable)."""

    left: int
    right: int
    kind: str
    note: str


@dataclass
class Said:
    written: str
    spoken: str  # same number of syllables as `written`
    changes: list[Change]


def split(ch: str) -> tuple[str, str, str]:
    c = ord(ch) - 0xAC00
    return CHO[c // 588], JUNG[c % 588 // 28], JONG[c % 28]


def join(lead: str, vowel: str, tail: str) -> str:
    return chr(0xAC00 + CHO.index(lead) * 588 + JUNG.index(vowel) * 28 + JONG.index(tail))


def pronounce(word: str) -> Said:
    """Pronunciation of the Hangul in `word`; anything else is dropped."""
    parts = [_run(r) for r in re.findall(r"[가-힣]+", word)]
    changes, at = [], 0
    for p in parts:
        changes += [Change(c.left + at, c.right + at, c.kind, c.note) for c in p.changes]
        at += len(p.written)
    return Said("".join(p.written for p in parts), "".join(p.spoken for p in parts), changes)


def _respell(word: str) -> tuple[str, list[Change]]:
    changes = []

    def swap(m: re.Match) -> str:
        old, new = m[0], LEXICON[m[0]]
        for i, (a, b) in enumerate(zip(old, new)):
            la, lb = split(a)[0], split(b)[0]
            at = m.start() + i
            if TENSE.get(la) == lb and at:
                changes.append(Change(at - 1, at, "tense", f"in this word {la} tightens to {lb}, with no puff of air"))
            elif la == "ㅇ" and lb in "ㄴㄹ" and old in _ADDED_MAP:
                changes.append(Change(at - 1, at, "added", f"an extra {lb} appears before {a}"))
            elif la == "ㅇ" != lb:
                changes.append(Change(at - 1, at, "link", f"the final consonant of {old[i - 1]} moves over as {lb}"))
            elif la == "ㄹ" and lb == "ㄴ":
                changes.append(Change(at - 1, at, "nasal", "ㄹ sounds as ㄴ here"))
        return new

    return _LEXICON_RE.sub(swap, word), changes


def _run(word: str) -> Said:
    text, changes = _respell(word)
    syl = [list(split(c)) for c in text]

    def note(i: int, j: int, kind: str, words: str) -> None:
        changes.append(Change(i, j, kind, words))

    forced = {m.end() for m in _FUTURE.finditer(word)}
    if (m := _PROMISE.search(word)) and split(word[m.start() - 1])[2] == "ㄹ":
        forced.add(m.start())
    if word not in _STEM_NOUNS and (m := _STEMS.match(word)):
        forced.add(m.end())

    for i in range(len(syl) - 1):
        tail, (lead, vowel, _) = syl[i][2], syl[i + 1]
        here, there = word[i], word[i + 1]
        if not tail:
            continue
        rest, last = (SPLIT[tail][0], SPLIT[tail][1]) if tail in SPLIT else ("", tail)

        if lead == "ㅇ":
            if tail == "ㅇ":
                continue
            if last == "ㅎ":
                note(i, i + 1, "silent", "ㅎ is silent before a vowel" + (f", so {rest} moves over" if rest else ""))
                syl[i][2], syl[i + 1][0] = "", rest or "ㅇ"
            elif last in "ㄷㅌ" and tail != "ㅆ" and vowel in "ㅣㅕ":
                new = {"ㄷ": "ㅈ", "ㅌ": "ㅊ"}[last]
                note(i, i + 1, "palatal", f"{last} becomes {new} before {there}")
                syl[i][2], syl[i + 1][0] = rest, new
            else:
                new = "ㅆ" if rest and last == "ㅅ" else last
                extra = " and tightens to ㅆ" if new != last else ""
                note(i, i + 1, "link", f"the final {last} of {here} moves onto {there}{extra}. Say them as one run, with no gap")
                syl[i][2], syl[i + 1][0] = rest, new
            continue

        if last == "ㅎ":
            if lead in "ㄱㄷㅈ":
                note(i, i + 1, "puff", f"ㅎ and {lead} merge into {PUFF[lead]}, with a strong puff of air")
                syl[i][2], syl[i + 1][0] = rest, PUFF[lead]
                continue
            if lead == "ㅅ":
                note(i, i + 1, "tense", "ㅎ disappears and ㅅ tightens to ㅆ")
                syl[i][2], syl[i + 1][0] = rest, "ㅆ"
                continue
            if rest:
                tail = last = rest  # 않는, 뚫는: carry on as plain ㄴ or ㄹ

        if lead == "ㅎ" and (last in STOP or tail in STOP):
            # The -히-/-혀- suffix only: 닫혀 [다처] but 맏형 [마텽].
            suffix = vowel == "ㅣ" or (vowel == "ㅕ" and syl[i + 1][2] in ("", "ㅆ"))
            if last == "ㄷ" and suffix:
                new, kind = "ㅊ", "palatal"
            elif last == "ㅈ" and suffix:
                new, kind = "ㅊ", "puff"
            else:
                new, kind = PUFF[STOP[last if last != "ㅅ" or tail != "ㅄ" else "ㅂ"]], "puff"
            keep = rest if tail in ("ㄵ", "ㄺ", "ㄼ") else ""
            note(i, i + 1, kind, f"{last} and ㅎ merge into {new}, with a strong puff of air")
            syl[i][2], syl[i + 1][0] = keep, new
            continue

        coda = CODA.get(tail, tail)
        if here == "밟":
            coda = "ㅂ"
        if tail == "ㄺ" and lead == "ㄱ" and here in _VERB_LG:
            coda = "ㄹ"
        hard = tail in STOP or here == "밟" or (tail in ("ㄵ", "ㄼ", "ㄾ", "ㄻ") and here not in "덟삶" and lead != "ㄴ")
        if lead in TENSE and (hard or i + 1 in forced):
            new = TENSE[lead]
            if hard and tail in STOP:
                note(i, i + 1, "tense", f"after the stopped {coda if coda in 'ㄱㄷㅂ' else 'final'} sound, {lead} tightens to {new}, with no puff of air")
            else:
                note(i, i + 1, "tense", f"{lead} tightens to {new} here, with no puff of air")
            syl[i + 1][0] = new
        elif lead == "ㄹ" and coda in "ㅁㅇㄱㄷㅂ":
            new = NASAL.get(coda, coda)
            both = f"{coda} becomes {new} and ㄹ becomes ㄴ" if new != coda else f"ㄹ becomes ㄴ after {coda}"
            note(i, i + 1, "nasal", f"{both}, all through the nose")
            coda, syl[i + 1][0] = new, "ㄴ"
        elif lead in "ㄴㅁ" and coda in NASAL:
            new = NASAL[coda]
            how = {"ㅇ": "Let it hum at the back of your mouth", "ㄴ": "Hum with your tongue tip up", "ㅁ": "Hum with your lips closed"}[new]
            note(i, i + 1, "nasal", f"the final {tail} becomes {new} before {lead}. {how}")
            coda = new
        elif (coda, lead) in (("ㄴ", "ㄹ"), ("ㄹ", "ㄴ")):
            note(i, i + 1, "long l", "ㄴ next to ㄹ also becomes ㄹ. Hold one long l")
            coda, syl[i + 1][0] = "ㄹ", "ㄹ"
        syl[i][2] = coda

    for i in range(1, len(syl) - 1):  # 편의점 [펴니점]; a final 의 may be the particle, so it stays
        if word[i] == "의" and syl[i][0] != "ㅇ":
            syl[i][1] = "ㅣ"
    if syl:
        syl[-1][2] = CODA.get(syl[-1][2], syl[-1][2])
    for i, s in enumerate(syl):
        if s[1] == "ㅢ" and split(word[i])[0] != "ㅇ":
            note(i, i, "vowel", "ㅢ after a consonant is just ㅣ")
            s[1] = "ㅣ"
        elif s[1] == "ㅕ" and s[0] in "ㅈㅉㅊ":
            note(i, i, "vowel", f"after {s[0]}, ㅕ is just ㅓ")
            s[1] = "ㅓ"
    return Said(word, "".join(join(*s) for s in syl), sorted(changes, key=lambda c: (c.left, c.right)))
