"""Reduced spoken forms with their full forms.

Hand-written on purpose: the LLM invents wrong expansions (e.g. 어딨어 from 어디예요), so it only writes sentences around these.
"""

import re

# form: (full written form, note)
REDUCTIONS: dict[str, tuple[str, str]] = {
    "근데": ("그런데", "But / by the way. The short form is the normal one in speech."),
    "그니까": ("그러니까", "I mean / exactly. Even shorter in fast talk: 근까."),
    "그럼": ("그러면", "Then / in that case. Also means \"of course\"."),
    "그치만": ("그렇지만", "But. Very casual."),
    "그쵸": ("그렇죠", "Right? / that's right. The 반말 version is 그치."),
    "그치": ("그렇지", "Right? / yeah. Used with friends."),
    "어딨어": ("어디 있어", "Where is it? The two words fuse into one."),
    "어딨어요": ("어디 있어요", "Where is it? The two words fuse into one."),
    "뭐": ("무엇", "What. 무엇 is almost never said aloud."),
    "뭘": ("무엇을", "What (as the object). In fast talk the ㄹ often drops too."),
    "이게": ("이것이", "This (as the subject)."),
    "그게": ("그것이", "That (as the subject). Also a hesitant way to start an explanation."),
    "이건": ("이것은", "As for this."),
    "그건": ("그것은", "As for that."),
    "이거": ("이것", "This thing."),
    "그거": ("그것", "That thing."),
    "난": ("나는", "As for me, in 반말."),
    "넌": ("너는", "As for you, in 반말."),
    "전": ("저는", "As for me, polite."),
    "걔": ("그 아이", "That person. Only for friends or younger people."),
    "얘기": ("이야기", "Talk / story. The short form is the usual one."),
    "얘기해": ("이야기해", "Talk / tell me."),
    "할 거야": ("할 것이야", "Going to do. Sounds like [할 꺼야]."),
    "할 거예요": ("할 것이에요", "Going to do, polite. Sounds like [할 꺼예요]."),
    "갈 거야": ("갈 것이야", "Going to go. Sounds like [갈 꺼야]."),
    "안 그래도": ("그렇지 않아도", "I was just about to / as it happens."),
    "맘에": ("마음에", "As in 맘에 들어, I like it."),
    "담에": ("다음에", "Next time / later."),
    "첨": ("처음", "First time."),
    "젤": ("제일", "The most."),
    "좀": ("조금", "A bit. Usually just softens a request."),
    "땜에": ("때문에", "Because of."),
}


def contains(sentence: str, form: str) -> bool:
    """Whether `form` stands as whole words in `sentence` (전 must not match 전화)."""
    return len(re.findall(rf"(?<!\w){re.escape(form)}(?!\w)", sentence)) > 0


def find(sentences: list[str]) -> list[dict]:
    """The known reduced forms used in `sentences`, in table order."""
    return [
        dict(form=f, full=full, note=note)
        for f, (full, note) in REDUCTIONS.items()
        if any(contains(s, f) for s in sentences)
    ]
