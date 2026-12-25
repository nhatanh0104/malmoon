"""Role-play missions: a real-life situation, an AI role, and goals the learner must reach by speaking."""

from pydantic import BaseModel


class Mission(BaseModel):
    id: str
    title: str
    title_ko: str
    level: int  # 1 easy, 2 medium, 3 hard
    scene: str  # shown to the learner
    role: str  # instructions for the model
    opener: str
    opener_en: str
    goals: list[str]
    phrases: list[str]  # useful chunks shown as help
    voice: str = "a"


MISSIONS = [
    Mission(
        id="cafe", title="Order at a café", title_ko="카페 주문", level=1,
        scene="You're at a busy café in Seoul. Order a drink the way you like it.",
        role="a friendly café barista in Seoul using polite staff speech (해요체/합니다체)",
        opener="어서 오세요! 주문하시겠어요?", opener_en="Welcome! Would you like to order?",
        goals=["Order a drink", "Say hot or iced, and a size", "Say whether it's for here or to go"],
        phrases=["아이스로 주세요", "톨 사이즈로요", "가져갈게요"],
    ),
    Mission(
        id="convenience", title="Convenience store run", title_ko="편의점", level=1,
        scene="You're paying at a convenience store and need to find one more thing.",
        role="a slightly tired part-time convenience store clerk who speaks short, polite sentences",
        opener="봉투 필요하세요?", opener_en="Do you need a bag?",
        goals=["Answer the bag question", "Ask where something is", "Say how you'll pay"],
        phrases=["봉투는 괜찮아요", "이거 어디 있어요?", "카드로 할게요"], voice="b",
    ),
    Mission(
        id="plans", title="Make weekend plans", title_ko="주말 약속", level=1,
        scene="A close friend calls. Agree on something to do this weekend, in 반말.",
        role="the learner's close Korean friend of the same age, speaking warm casual 반말 with natural fillers",
        opener="야, 이번 주말에 뭐 해?", opener_en="Hey, what are you doing this weekend?",
        goals=["Say if you're free", "Suggest an activity", "Fix a time and place"],
        phrases=["나 시간 돼", "영화 볼래?", "몇 시에 볼까?"],
    ),
    Mission(
        id="taxi", title="Take a taxi", title_ko="택시", level=1,
        scene="You just got into a taxi and you're in a bit of a hurry.",
        role="a chatty middle-aged taxi driver using polite 해요체 who likes small talk",
        opener="안녕하세요, 어디로 모실까요?", opener_en="Hello, where to?",
        goals=["Say where you're going", "Ask how long it takes", "Ask to be dropped off at a spot"],
        phrases=["강남역으로 가 주세요", "얼마나 걸려요?", "여기서 내려 주세요"], voice="b",
    ),
    Mission(
        id="restaurant", title="Dinner at a restaurant", title_ko="식당", level=2,
        scene="You're at a Korean barbecue place and not sure what to get.",
        role="an energetic Korean barbecue restaurant server using polite speech, quick but kind",
        opener="몇 분이세요? 편한 데 앉으세요.", opener_en="How many of you? Sit wherever you like.",
        goals=["Say how many people", "Ask for a recommendation", "Order food", "Ask for something extra"],
        phrases=["두 명이요", "뭐가 제일 맛있어요?", "반찬 좀 더 주세요"], voice="b",
    ),
    Mission(
        id="smalltalk", title="Meet someone new", title_ko="첫 만남", level=2,
        scene="You're at a friend's party, talking with someone you've never met.",
        role="a curious, friendly person around 30 meeting the learner for the first time at a party, using 해요체",
        opener="안녕하세요! 민지 씨 친구분이세요?", opener_en="Hi! Are you Minji's friend?",
        goals=["Introduce yourself", "Ask about their job or hobby", "React to something they say", "Suggest keeping in touch"],
        phrases=["말씀 많이 들었어요", "무슨 일 하세요?", "카톡 아이디 알려 주세요"],
    ),
    Mission(
        id="late", title="You're running late", title_ko="약속에 늦었을 때", level=2,
        scene="Your friend has been waiting for 30 minutes. They're a little annoyed.",
        role="the learner's close friend who has waited 30 minutes and is playfully annoyed, speaking 반말",
        opener="야, 너 어디야? 나 30분째 기다리고 있어.", opener_en="Hey, where are you? I've been waiting 30 minutes.",
        goals=["Apologise", "Explain why you're late", "Say when you'll arrive", "Offer to make it up to them"],
        phrases=["진짜 미안해", "차가 너무 막혀", "내가 밥 살게"],
    ),
    Mission(
        id="exchange", title="Exchange clothes", title_ko="옷 교환", level=2,
        scene="You bought a shirt yesterday and it doesn't fit.",
        role="a polite clothing shop assistant who asks for the receipt and the reason",
        opener="안녕하세요, 뭐 도와드릴까요?", opener_en="Hello, how can I help you?",
        goals=["Say you want an exchange", "Explain the problem", "Ask for another size or colour"],
        phrases=["이거 교환하고 싶어요", "좀 작아요", "한 사이즈 큰 거 있어요?"],
    ),
    Mission(
        id="pharmacy", title="At the pharmacy", title_ko="약국", level=2,
        scene="You feel sick and need medicine.",
        role="a caring, efficient pharmacist using polite speech who asks about symptoms",
        opener="어디가 안 좋으세요?", opener_en="What's bothering you?",
        goals=["Describe your symptoms", "Say since when", "Ask how to take the medicine"],
        phrases=["목이 아프고 열이 나요", "어제부터요", "하루에 몇 번 먹어요?"], voice="b",
    ),
    Mission(
        id="gossip", title="Catch up and gossip", title_ko="수다", level=3,
        scene="Your friend has big news. Keep the story going with lots of reactions.",
        role=(
            "the learner's best friend telling a juicy but harmless story bit by bit in fast casual 반말 with fillers "
            "(근데, 막, 그니까) and light everyday slang; pause often so the learner has to react and ask"
        ),
        opener="야, 대박. 나 어제 무슨 일 있었는지 알아?", opener_en="Dude, crazy. Do you know what happened to me yesterday?",
        goals=["React with surprise", "Ask what happened next", "Give your opinion", "Share something of your own"],
        phrases=["헐, 진짜?", "그래서 어떻게 됐어?", "나도 그런 적 있어"],
    ),
    Mission(
        id="coworkers", title="Lunch with coworkers", title_ko="회사 점심", level=3,
        scene="First week at a Korean company. A senior coworker takes you to lunch.",
        role="a kind senior coworker (대리) at a Korean company making lunch small talk in polite 해요체",
        opener="회사는 좀 어때요? 적응은 잘 되고 있어요?", opener_en="How's the company? Are you settling in well?",
        goals=["Say how work is going", "Ask your coworker a question", "Talk about food", "Thank them politely"],
        phrases=["아직 적응 중이에요", "이 근처에 맛집 있어요?", "잘 먹었습니다"], voice="b",
    ),
    Mission(
        id="disagree", title="Disagree nicely", title_ko="의견 차이", level=3,
        scene="Your friend wants to go camping in winter. You'd rather not. Talk them round.",
        role="the learner's stubborn but cheerful friend who really wants to go winter camping, speaking 반말",
        opener="우리 다음 주에 캠핑 가자! 겨울 캠핑 진짜 재밌대.", opener_en="Let's go camping next week! They say winter camping is really fun.",
        goals=["Disagree softly", "Give a reason", "Offer an alternative", "Reach an agreement"],
        phrases=["글쎄, 난 좀...", "너무 춥지 않을까?", "차라리 이건 어때?"],
    ),
]

BY_ID = {m.id: m for m in MISSIONS}
