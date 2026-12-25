"""Curated everyday spoken Korean (hand-written, not LLM output, so register labels stay reliable).

Each row: (ko, en, register, example, example_en, note). Register: casual = friends / younger people only,
polite = safe with anyone, any = works in both. `ko` is the flashcard key, so renaming one orphans a saved card.
"""

import random
from datetime import date

CATEGORIES = {
    "reactions": ("맞장구", "Reactions", "Show you're listening. Koreans react constantly, and silence feels cold."),
    "connectors": ("말버릇", "Fillers & connectors", "What people say while thinking or changing direction."),
    "contractions": ("줄임", "Spoken forms", "How written Korean shrinks in real speech. Learn these to understand fast talk."),
    "daily": ("일상", "Everyday chunks", "Whole phrases to say without building them word by word."),
    "feelings": ("감정", "Moods & opinions", "Say how you feel without sounding like a textbook."),
    "slang": ("속어", "Everyday slang", "Settled slang people use all the time."),
    "trending": ("유행어", "Trendy & internet", "Newer or meme-like. Understand them first, and use them sparingly with friends."),
    "texting": ("카톡", "KakaoTalk", "Chat-only spellings and abbreviations."),
}

_ROWS: dict[str, list[tuple[str, str, str, str, str, str]]] = {
    "reactions": [
        ("진짜?", "Really?", "casual", "진짜? 언제부터?", "Really? Since when?", "Polite: 진짜요?"),
        ("그러게", "I know, right / true", "casual", "그러게, 오늘 진짜 춥다.", "I know, it's really cold today.", "Agrees with something you hadn't said yourself. Polite: 그러게요."),
        ("맞아 맞아", "Right, right", "casual", "맞아 맞아, 나도 그렇게 생각했어.", "Right, right, I thought so too.", "Usually doubled. Polite: 맞아요."),
        ("아 그래요?", "Oh, is that so?", "polite", "아 그래요? 몰랐어요.", "Oh, really? I didn't know.", "Rising tone shows interest; a flat tone can sound bored."),
        ("대박", "Wow / awesome / no way", "casual", "대박, 진짜 합격했어?", "No way, you really passed?", "For good or shocking news."),
        ("헐", "Whoa / OMG", "casual", "헐, 벌써 12시야?", "Whoa, it's already 12?", "Surprise or disbelief."),
        ("그럴 수 있지", "That can happen / fair enough", "casual", "괜찮아, 그럴 수 있지.", "It's okay, that can happen.", "Comforting or accepting."),
        ("어쩐지", "No wonder", "any", "어쩐지 피곤해 보이더라.", "No wonder you looked tired.", "When something suddenly makes sense."),
        ("아이고", "Oh no / oh dear", "any", "아이고, 많이 힘들었겠다.", "Oh no, that must have been hard.", "Sympathy, tiredness or mild dismay."),
        ("설마", "No way / surely not", "any", "설마, 농담이지?", "No way, you're joking, right?", "You hope or believe it isn't true."),
        ("다행이다", "What a relief", "casual", "안 다쳤어? 다행이다.", "You're not hurt? What a relief.", "Polite: 다행이에요."),
        ("좋겠다", "Lucky you / I'm jealous", "casual", "제주도 가? 좋겠다!", "You're going to Jeju? Lucky you!", "Friendly envy. Polite: 좋겠어요."),
        ("말도 안 돼", "That's ridiculous / no way", "casual", "이게 5만 원이라고? 말도 안 돼.", "This is 50,000 won? No way.", "Polite: 말도 안 돼요."),
        ("그래서?", "And then? / so?", "casual", "그래서? 어떻게 됐어?", "And then? What happened?", "Keeps a story going. Sharp tone = \"so what?\""),
    ],
    "connectors": [
        ("근데", "but / by the way", "any", "근데 너 밥 먹었어?", "By the way, have you eaten?", "Short for 그런데. Often just changes the topic."),
        ("그니까", "I mean / exactly", "casual", "그니까, 내 말이 그 말이야.", "Exactly, that's what I'm saying.", "Short for 그러니까. In speech the short forms are more common than the full one."),
        ("있잖아", "you know / hey, listen", "casual", "있잖아, 나 할 말 있어.", "Hey, I have something to tell you.", "Opens a topic. Polite: 있잖아요."),
        ("뭐랄까", "how should I put it", "any", "뭐랄까, 좀 어색했어.", "How should I put it, it was a bit awkward.", "Buys time while you look for the word."),
        ("약간", "kind of / a bit", "any", "약간 매운데 맛있어요.", "It's kind of spicy but tasty.", "Very common softener, like \"kinda\"."),
        ("좀", "a bit / please (softener)", "any", "물 좀 주세요.", "Could I have some water, please.", "Makes requests softer."),
        ("막", "like / just (going on and on)", "casual", "사람들이 막 뛰어왔어.", "People just came running.", "Adds energy when telling a story."),
        ("일단", "first / for now", "any", "일단 밥부터 먹자.", "Let's eat first.", "Extremely common when making plans."),
        ("어쨌든", "anyway", "any", "어쨌든 잘 끝났어요.", "Anyway, it ended well.", "Returns to the main point. 아무튼 is similar."),
        ("솔직히", "honestly", "any", "솔직히 좀 별로였어.", "Honestly, it wasn't great.", "Comes before a frank opinion."),
        ("사실은", "actually / to tell the truth", "any", "사실은 저도 처음이에요.", "Actually, it's my first time too.", "Often just 사실."),
        ("그러면", "then / in that case", "any", "그러면 내일 봐요.", "Then see you tomorrow.", "Shrinks to 그럼 in speech."),
        ("음, 글쎄요", "Hmm, I'm not sure", "polite", "음, 글쎄요. 생각해 볼게요.", "Hmm, I'm not sure. I'll think about it.", "A gentle way not to say no."),
    ],
    "contractions": [
        ("뭐 해?", "What are you doing?", "casual", "지금 뭐 해?", "What are you doing now?", "무엇을 해? → 뭘 해? → 뭐 해?"),
        ("이거", "this (thing)", "any", "이거 얼마예요?", "How much is this?", "이것 → 이거. Also 그거, 저거."),
        ("이게", "this (as subject)", "any", "이게 더 예뻐요.", "This one is prettier.", "이것이 → 이게."),
        ("내 거", "mine", "casual", "그거 내 거야.", "That's mine.", "것 → 거. Usually said [내 꺼]. Humble: 제 거예요."),
        ("할 거야", "I'm going to do (it)", "casual", "나 내일 운동할 거야.", "I'm going to work out tomorrow.", "할 것이야 → 할 거야, said [할 꺼야]."),
        ("할게", "I'll do it (promise)", "casual", "내가 할게.", "I'll do it.", "Written 할게, said [할께]. Polite: 할게요."),
        ("난", "as for me", "casual", "난 괜찮아.", "I'm fine.", "나는 → 난. 저는 → 전."),
        ("어딨어?", "Where is it / are you?", "casual", "너 지금 어딨어?", "Where are you right now?", "어디 있어 → 어딨어."),
        ("그런 게 아니라", "it's not like that, it's...", "any", "그런 게 아니라 시간이 없었어요.", "It's not that, I just had no time.", "그런 것이 → 그런 게."),
        ("어떡해", "What do I do! / oh no", "casual", "어떡해, 지갑 놓고 왔어.", "Oh no, I left my wallet.", "어떻게 해 → 어떡해. Different from 어떻게 (how)."),
        ("얘기하다", "to talk", "any", "나중에 얘기해요.", "Let's talk later.", "이야기 → 얘기 almost always in speech."),
        ("걔", "that kid / he, she", "casual", "걔 오늘 안 왔어.", "They didn't come today.", "그 아이 → 걔. Only for friends or younger people."),
        ("안 그래도", "I was just about to / as it happens", "any", "안 그래도 전화하려고 했어요.", "I was just about to call you.", "Short for 그렇지 않아도."),
        ("하고 싶은데", "I'd like to, but...", "any", "저도 가고 싶은데 시간이 없어요.", "I want to go too, but I have no time.", "Trailing off after ~는데 is a complete, polite hint."),
    ],
    "daily": [
        ("밥 먹었어?", "Have you eaten? (how are you)", "casual", "왔어? 밥 먹었어?", "You're here? Have you eaten?", "Often a caring hello. Polite: 식사하셨어요?"),
        ("수고하세요", "Take care (to someone working)", "polite", "감사합니다. 수고하세요!", "Thank you. Take care!", "Said when leaving shops and taxis. Avoid it with your boss."),
        ("잠시만요", "Just a moment / excuse me", "polite", "잠시만요, 내릴게요.", "Excuse me, I'm getting off.", "Works for getting past people too."),
        ("이거 하나 주세요", "One of these, please", "polite", "이거 하나 주세요. 포장이요.", "One of these, please. To go.", "Point and say it anywhere."),
        ("봉투 필요 없어요", "I don't need a bag", "polite", "아니요, 봉투 필요 없어요.", "No, I don't need a bag.", "The convenience store question is 봉투 필요하세요?"),
        ("여기서 먹고 갈게요", "I'll have it here", "polite", "여기서 먹고 갈게요.", "I'll have it here.", "To go: 포장해 주세요 / 가져갈게요."),
        ("저기요", "Excuse me (calling staff)", "polite", "저기요, 여기 물 좀 주세요.", "Excuse me, some water here please.", "The neutral way to call staff."),
        ("거의 다 왔어", "I'm almost there", "casual", "미안, 거의 다 왔어!", "Sorry, I'm almost there!", "Polite: 거의 다 왔어요."),
        ("어디쯤이야?", "Whereabouts are you?", "casual", "나 도착했어. 어디쯤이야?", "I've arrived. Whereabouts are you?", "Polite: 어디쯤이세요?"),
        ("나중에 밥 한번 먹자", "Let's grab a meal sometime", "casual", "오랜만이다! 나중에 밥 한번 먹자.", "Long time no see! Let's grab a meal sometime.", "Often friendly politeness, not a fixed plan."),
        ("먼저 들어가 볼게요", "I'll head out first", "polite", "저 먼저 들어가 볼게요.", "I'll head out first.", "Standard when leaving work or a gathering."),
        ("별일 없지?", "Everything okay? / what's new?", "casual", "요즘 별일 없지?", "Everything okay these days?", "Checking in with someone you know."),
        ("그냥", "just / no special reason", "any", "그냥 전화해 봤어.", "I just felt like calling.", "A full answer to 왜?"),
        ("아무거나", "anything (is fine)", "any", "난 아무거나 괜찮아.", "Anything's fine with me.", "The classic answer to 뭐 먹을래?"),
        ("뭐 먹을래?", "What do you want to eat?", "casual", "저녁에 뭐 먹을래?", "What do you want for dinner?", "~ㄹ래? asks what someone feels like."),
        ("다시 한번 말해 주세요", "Please say that again", "polite", "죄송한데 다시 한번 말해 주세요.", "Sorry, please say that again.", "Add 천천히 for slowly."),
        ("조심히 가", "Get home safe", "casual", "늦었다. 조심히 가!", "It's late. Get home safe!", "Polite: 조심히 가세요."),
        ("신경 쓰지 마", "Don't worry about it", "casual", "괜찮으니까 신경 쓰지 마.", "It's fine, don't worry about it.", "Polite: 신경 쓰지 마세요."),
    ],
    "feelings": [
        ("귀찮아", "I can't be bothered", "casual", "오늘은 나가기 귀찮아.", "I can't be bothered to go out today.", "No neat English word. Very common."),
        ("답답해", "It's frustrating / stifling", "casual", "말이 안 나와서 답답해.", "It's frustrating that I can't get the words out.", "For stuck situations or stuffy rooms."),
        ("아쉬워", "It's a shame / I wish it were more", "casual", "벌써 가? 아쉬워.", "Leaving already? That's a shame.", "Milder than 슬퍼."),
        ("별로야", "It's not great", "casual", "그 영화는 좀 별로야.", "That movie isn't great.", "Polite: 별로예요."),
        ("괜찮네", "Not bad / pretty good", "casual", "오, 이 집 괜찮네.", "Oh, this place is pretty good.", "~네 shows you just noticed. Polite: 괜찮네요."),
        ("어색해", "It's awkward", "casual", "처음 만나서 좀 어색해.", "We just met, so it's a bit awkward.", "For people, silence or clothes."),
        ("신나", "I'm excited / pumped", "casual", "내일 여행 가서 너무 신나!", "I'm going on a trip tomorrow, so excited!", "Energetic fun, happening now."),
        ("설레", "My heart flutters", "casual", "첫 출근이라 설레.", "It's my first day at work, so I'm all aflutter.", "People often say 설레여, but 설레 is the standard form."),
        ("속상해", "I'm upset / hurt", "casual", "시험을 못 봐서 속상해.", "I'm upset because I did badly on the test.", "Hurt and disappointed, not angry."),
        ("피곤해 죽겠어", "I'm dead tired", "casual", "어제 못 자서 피곤해 죽겠어.", "I couldn't sleep, I'm dead tired.", "~아/어 죽겠어 works with 배고파, 더워, 추워."),
        ("기분 탓인가", "Maybe it's just me", "any", "기분 탓인가? 좀 추운데.", "Maybe it's just me, but it's kind of cold.", "When you're not sure you're imagining it."),
        ("완전 좋아", "I totally love it", "casual", "이 노래 완전 좋아.", "I totally love this song.", "완전 as \"totally\" is casual."),
    ],
    "slang": [
        ("꿀팁", "great tip / life hack", "casual", "꿀팁 하나 알려 줄게.", "Let me give you a great tip.", "꿀 (honey) = really good."),
        ("꿀잼", "super fun", "casual", "그 드라마 꿀잼이야.", "That drama is super fun.", "Opposite: 노잼 (boring)."),
        ("노잼", "boring / not funny", "casual", "솔직히 노잼이었어.", "Honestly it was boring.", "No + 재미. Can sting if said about a person."),
        ("썸 타다", "to be more than friends, not yet dating", "casual", "둘이 썸 타는 것 같아.", "I think those two have a thing going on.", "From \"something\"."),
        ("읽씹", "leaving someone on read", "casual", "나 또 읽씹 당했어.", "I got left on read again.", "읽고 씹다. 안읽씹 = ignoring without opening."),
        ("심쿵", "heart skipping a beat", "casual", "웃는 거 보고 심쿵했어.", "My heart skipped when I saw that smile.", "심장이 쿵."),
        ("단짠", "sweet and salty", "casual", "이 과자 완전 단짠이야.", "This snack is totally sweet and salty.", "단짠단짠 = an addictive sweet/salty cycle."),
        ("맛집", "a great place to eat", "any", "여기 진짜 맛집이에요.", "This place is seriously good.", "Safe with everyone. Now standard vocabulary."),
        ("혼밥", "eating alone", "any", "오늘은 혼밥했어요.", "I ate alone today.", "혼자 + 밥. Also 혼술, drinking alone."),
        ("치맥", "chicken and beer", "any", "퇴근하고 치맥 어때?", "Chicken and beer after work?", "치킨 + 맥주."),
        ("아싸", "a loner / outsider", "casual", "나 학교에서 완전 아싸였어.", "I was a total loner at school.", "From \"outsider\". Mostly about yourself, as a joke."),
        ("꼰대", "a preachy know-it-all", "casual", "나 방금 좀 꼰대 같았어?", "Did I sound like a preachy old person just now?", "Insulting if aimed at someone. Never to their face."),
        ("가성비", "value for money", "any", "이 노트북 가성비 좋아요.", "This laptop is good value.", "Safe everywhere, even at work."),
        ("멘붕", "mental breakdown / total panic", "casual", "지하철 놓쳐서 멘붕 왔어.", "I missed the subway and panicked.", "멘탈 붕괴."),
        ("존맛", "insanely delicious", "casual", "이 떡볶이 존맛이야.", "This tteokbokki is insanely good.", "존 comes from a swear word. Close friends only; 진짜 맛있어 is always safe."),
        ("내돈내산", "bought with my own money", "casual", "이건 내돈내산 후기야.", "This is a review of something I paid for myself.", "Used for honest, unsponsored reviews."),
    ],
    "trending": [
        ("갓생", "a super productive life", "casual", "내일부터 갓생 살 거야.", "I'm living my best productive life from tomorrow.", "God + 인생. Still in daily use."),
        ("킹받네", "so annoying (jokingly)", "casual", "아 진짜 킹받네.", "Ugh, that's so annoying.", "King + 열받네. Playful, not real anger."),
        ("럭키비키", "lucky me! / all the better", "casual", "비 와서 시원하네. 완전 럭키비키잖아!", "The rain cooled things down. Lucky me!", "From Jang Won-young's positive outlook."),
        ("밤티", "ugly / tacky / meh", "casual", "내 사진 완전 밤티야.", "My photo looks awful.", "Meme word. About yourself or things; rude about someone's looks."),
        ("얼죽아", "iced americano even if I freeze", "casual", "난 겨울에도 얼죽아야.", "I drink iced americano even in winter.", "얼어 죽어도 아이스 아메리카노."),
        ("중꺾마", "what matters is an unbroken spirit", "casual", "괜찮아, 중꺾마잖아.", "It's fine, never give up, right?", "중요한 건 꺾이지 않는 마음."),
        ("알잘딱깔센", "do it well, without being told", "casual", "알잘딱깔센하게 부탁해.", "Just do your thing and make it good.", "알아서 잘 딱 깔끔하고 센스 있게."),
        ("스불재", "a disaster of my own making", "casual", "숙제를 안 해서 스불재야.", "I didn't do my homework, so it's my own fault.", "스스로 불러온 재앙."),
        ("너 T야?", "Are you a T? (so unfeeling)", "casual", "나 슬프다니까. 너 T야?", "I said I'm sad. Are you a T or what?", "MBTI joke when someone answers with logic, not sympathy."),
        ("꾸안꾸", "effortlessly stylish", "casual", "오늘 옷 꾸안꾸 느낌이다.", "Your outfit has that effortless look today.", "꾸민 듯 안 꾸민 듯."),
        ("오운완", "today's workout: done", "casual", "오운완! 이제 치킨 먹자.", "Workout done! Now let's eat chicken.", "오늘 운동 완료. Common as a hashtag."),
        ("할많하않", "I've a lot to say, but I won't", "casual", "그 사람 얘기는 할많하않.", "About that person... no comment.", "할 말은 많지만 하지 않겠다."),
    ],
    "texting": [
        ("ㅋㅋㅋ", "haha", "casual", "아 웃겨 ㅋㅋㅋ", "That's so funny haha", "A single ㅋ can look cold or sarcastic."),
        ("ㅠㅠ", "crying / so sad", "casual", "오늘 못 가 ㅠㅠ", "I can't make it today, so sad", "Eyes with tears. Also ㅜㅜ."),
        ("ㅇㅇ", "yeah", "casual", "ㅇㅇ 알겠어", "Yeah, got it", "응응. Can feel curt."),
        ("ㄱㄱ", "let's go", "casual", "7시에 ㄱㄱ", "7 o'clock, let's go", "고고."),
        ("ㄴㄴ", "nope", "casual", "ㄴㄴ 나 집이야", "Nope, I'm home", "노노."),
        ("ㄱㅅ", "thx", "casual", "오 ㄱㅅ", "Oh, thx", "감사. Friends only."),
        ("ㅊㅋ", "congrats", "casual", "합격 ㅊㅋㅊㅋ", "Congrats on passing", "축하 written as it sounds."),
        ("ㄹㅇ", "for real", "casual", "ㄹㅇ 맛있음", "For real, it's delicious", "리얼. People say 레알 or 리얼 out loud."),
        ("점메추", "recommend me a lunch", "casual", "점메추 좀 해 줘", "Tell me what to have for lunch", "점심 메뉴 추천. Dinner: 저메추."),
        ("넵", "yes, got it", "polite", "넵, 확인했습니다!", "Yes, got it, I've checked!", "Brisk and polite. The classic work-chat reply."),
    ],
}

PHRASES: list[dict] = [
    dict(ko=ko, en=en, register=reg, example=ex, example_en=ex_en, note=note, category=cat)
    for cat, rows in _ROWS.items()
    for ko, en, reg, ex, ex_en, note in rows
]


def daily(day: date, saved: set[str], n: int = 5) -> list[dict]:
    """`n` phrases for `day`, each from a different category. Depends only on the date, so saving one doesn't reshuffle."""
    rng = random.Random(day.toordinal())
    picks = [rng.choice([p for p in PHRASES if p["category"] == c]) for c in rng.sample([c for c in _ROWS if c != "texting"], n)]
    return [p | {"saved": p["ko"] in saved} for p in picks]
