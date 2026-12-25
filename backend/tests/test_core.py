import io
import json
import struct
import threading
import wave
from binascii import crc32
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from sqlalchemy import text
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine
from websockets.exceptions import ConnectionClosed
from websockets.sync.server import serve

from app.db import add_missing_columns, get_session
from app.main import app
from app.models import local_day
from app.routers.stats import streak
from app.services import challenges, content, llm, match, missions, phrases, reductions, sounds, speech, srs, tips, transcribe, tts, tutor
from app.services.content import LessonBody

TODAY = date(2026, 10, 25)
EVALS = Path(__file__).parents[1] / "evals"

AZURE_SAMPLE = {
    "DisplayText": "안녕하세요 저는 학생이에요.",
    "NBest": [
        {
            "PronunciationAssessment": {"AccuracyScore": 78, "FluencyScore": 85, "CompletenessScore": 100, "PronScore": 81},
            "Words": [
                {
                    "Word": "안녕하세요",
                    "PronunciationAssessment": {"AccuracyScore": 95, "ErrorType": "None"},
                    "Syllables": [{"Syllable": "an", "Grapheme": "안", "PronunciationAssessment": {"AccuracyScore": 97}}],
                    "Phonemes": [],
                },
                {
                    "Word": "학생이에요",
                    "PronunciationAssessment": {"AccuracyScore": 52, "ErrorType": "Mispronunciation"},
                    "Syllables": [
                        {"Syllable": "hak", "Grapheme": "학", "PronunciationAssessment": {"AccuracyScore": 41}},
                        {"Syllable": "saeng", "Grapheme": "생", "PronunciationAssessment": {"AccuracyScore": 80}},
                    ],
                    "Phonemes": [],
                },
                {"Word": "저는", "PronunciationAssessment": {"AccuracyScore": 0, "ErrorType": "Omission"}},
            ],
        }
    ],
}


def tip_for(word, weak):
    units = [speech.Unit(c, 40 if i == weak else 95) for i, c in enumerate(word)]
    return tips.feedback(speech.Assessment(word, 60, 90, 100, 60, [speech.WordScore(word, 60, "None", units, [])]))


@pytest.mark.parametrize("name", ["tips.tsv", "everyday.tsv"])
def test_sound_changes(name):
    rows = [line.split("\t") for line in (EVALS / name).read_text().splitlines()]
    wrong = {r[0]: sounds.pronounce(r[0]).spoken for r in rows if sounds.pronounce(r[0]).spoken not in r[1].split("/")}
    assert wrong == {}


@pytest.mark.parametrize("word, said", [
    ("상대가", "상대가"), ("대가", "대까"), ("알지", "알지"), ("갈게", "갈께"), ("만들게요", "만들께요"), ("맏형", "마텽"), ("닫혀", "다처"),
    ("닭과", "닥꽈"), ("읽고", "일꼬"), ("별일", "별릴"), ("편의점", "펴니점"), ("할많하않", "할만하안"), ("신고", "신고"), ("", ""),
])
def test_sound_change_exceptions(word, said):
    assert sounds.pronounce(word).spoken == said


def test_tip_names_the_sound_change():
    assert "[학꾜]" in tip_for("학교", 1) and "tightens to ㄲ" in tip_for("학교", 1)
    assert "[함니다]" in tip_for("합니다", 0) and "Close your lips and stop" not in tip_for("합니다", 0)
    assert "[가치]" in tip_for("같이", 0)
    assert "is said [" not in tip_for("나무", 1)


def test_every_syllable_of_every_phrase_has_a_tip():
    for phrase in phrases.PHRASES:
        for word in phrase["ko"].split():
            for i in range(len(speech.hangul_syllables(word))):
                assert tips.syllable_tip(word, i)


def test_drill_explanation_comes_from_rules_not_the_model(monkeypatch):
    invented = LessonBody(title="연습", title_en="Practice", situation="ㄱ is like a cat", lines=[], vocab=[], grammar=[])
    monkeypatch.setattr(content.llm, "ask_json", lambda *a, **k: invented)
    body = content.generate_drill([{"unit": "교", "kind": "syllable", "words": ["학교"]}])
    assert "[학꾜]" in body.situation and "cat" not in body.situation


@pytest.mark.parametrize("has_mistake, fixed, shown", [
    (False, "점심을 먹었어요", ""),
    (True, "점심을 먹었어요", ""),  # only puts a dropped particle back
    (True, "점심 먹었어요.", ""),
    (True, "점심 **먹을래요**", "점심 먹을래요"),
])
def test_tutor_shows_only_real_corrections(monkeypatch, has_mistake, fixed, shown):
    result = tutor.Check(checked="", has_mistake=has_mistake, corrected_ko=fixed, explanation="why")
    monkeypatch.setattr(tutor.llm, "ask_json", lambda *a, **k: result)
    assert tutor.check("점심 먹었어요")[1] == shown


def test_ask_json_unwraps_schema_shaped_answers(monkeypatch):
    monkeypatch.setattr(llm, "ask", lambda *a, **k: '{"properties": {"ko": "네", "en": "Yes"}}')
    assert llm.ask_json("", tutor.Suggestion, "").ko == "네"


def test_srs_again_resets():
    ease, interval, reps, due = srs.schedule(2.5, 10, 4, "again", TODAY)
    assert (interval, reps, due) == (0, 0, TODAY)
    assert ease < 2.5


def test_srs_good_progression():
    state = (2.5, 0, 0)
    intervals = []
    for _ in range(4):
        ease, interval, reps, _due = srs.schedule(*state, "good", TODAY)
        state = (ease, interval, reps)
        intervals.append(interval)
    assert intervals[:2] == [1, 4]
    assert intervals[2] > intervals[1] and intervals[3] > intervals[2]


def test_srs_ease_floor():
    ease = 1.3
    for _ in range(5):
        ease, *_ = srs.schedule(ease, 1, 1, "hard", TODAY)
    assert ease >= 1.3


def test_parse_assessment_and_weak_units():
    a = speech.parse_assessment(AZURE_SAMPLE)
    assert a.pron_score == 81 and a.words[0].syllables[0].text == "안"
    weak = speech.weak_units(a)
    assert {"word": "학생이에요", "unit": "학", "unit_kind": "syllable", "error_type": "Mispronunciation", "score": 41.0} in weak
    assert any(w["error_type"] == "Omission" and w["unit"] == "저는" for w in weak)
    assert not any(w["word"] == "안녕하세요" for w in weak)


def test_korean_empty_labels_recovered():
    # Real ko-KR shape: Syllables/Phonemes have scores but empty labels.
    raw = {
        "DisplayText": "김밥 블랙",
        "NBest": [{
            "PronunciationAssessment": {"AccuracyScore": 70, "FluencyScore": 80, "CompletenessScore": 100, "PronScore": 72},
            "Words": [
                {"Word": "김밥", "PronunciationAssessment": {"AccuracyScore": 70, "ErrorType": "None"},
                 "Syllables": [{"Syllable": "", "PronunciationAssessment": {"AccuracyScore": 95}},
                               {"Syllable": "", "PronunciationAssessment": {"AccuracyScore": 40}}],
                 "Phonemes": [{"Phoneme": "", "PronunciationAssessment": {"AccuracyScore": s}} for s in (90, 95, 100, 30, 50, 40)]},
                # 블랙 = ㅂㅡㄹ ㄹㅐㄱ → 6 phonemes, no syllables: rebuilt from phonemes
                {"Word": "블랙", "PronunciationAssessment": {"AccuracyScore": 60, "ErrorType": "Mispronunciation"},
                 "Phonemes": [{"Phoneme": "", "PronunciationAssessment": {"AccuracyScore": s}} for s in (90, 90, 90, 30, 60, 30)]},
                # count mismatch → no labels, falls back to word level
                {"Word": "로제의", "PronunciationAssessment": {"AccuracyScore": 50, "ErrorType": "Mispronunciation"},
                 "Phonemes": [{"Phoneme": "", "PronunciationAssessment": {"AccuracyScore": 50}}] * 4},
            ],
        }],
    }
    a = speech.parse_assessment(raw)
    assert [u.text for u in a.words[0].syllables] == ["김", "밥"]
    assert [u.text for u in a.words[0].phonemes] == list("ㄱㅣㅁㅂㅏㅂ")
    assert [(u.text, u.score) for u in a.words[1].syllables] == [("블", 90.0), ("랙", 40.0)]
    assert a.words[2].syllables == [] and a.words[2].phonemes == []
    weak = speech.weak_units(a)
    assert {(w["unit"], w["unit_kind"]) for w in weak} == {("밥", "syllable"), ("랙", "syllable"), ("로제의", "word")}
    assert all(w["unit"] for w in weak)


def test_extract_json_variants():
    assert llm.extract_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert llm.extract_json('Sure! {"a": {"b": 2}} done') == {"a": {"b": 2}}
    with pytest.raises(ValueError):
        llm.extract_json("no json here")


def test_lesson_body_validates():
    body = LessonBody.model_validate(
        {
            "title": "카페에서",
            "title_en": "At a café",
            "situation": "Ordering coffee.",
            "lines": [{"speaker": "A", "ko": "아메리카노 한 잔 주세요.", "en": "One americano, please."}],
            "vocab": [{"ko": "잔", "en": "cup (counter)", "example": "물 한 잔 주세요."}],
            "grammar": [],
        }
    )
    assert body.source_url == ""


def test_streak():
    days = {TODAY - timedelta(days=i) for i in (1, 2, 3, 5)}
    assert streak(days, TODAY) == 3  # yesterday-ending streak still counts
    assert streak(days | {TODAY}, TODAY) == 4
    assert streak(set(), TODAY) == 0


def test_phrases_are_well_formed():
    kos = [p["ko"] for p in phrases.PHRASES]
    assert len(kos) == len(set(kos))  # ko is the unique flashcard key
    assert {p["register"] for p in phrases.PHRASES} == {"casual", "polite", "any"}
    assert all(all(p.values()) for p in phrases.PHRASES)


def test_daily_phrases_stable_and_varied():
    first = phrases.daily(TODAY, set())
    after = phrases.daily(TODAY, {first[0]["ko"]})
    assert [p["ko"] for p in first] == [p["ko"] for p in after]
    assert after[0]["saved"] and not first[0]["saved"]
    assert len({p["category"] for p in first}) == 5


def test_missions_have_unique_ids():
    assert len(missions.BY_ID) == len(missions.MISSIONS)


def test_dictation_keeps_only_sentences_using_the_form():
    def make(form, ko):
        return challenges.Sentence(form=form, ko=ko, en="x")

    items = challenges.to_items(
        [make("어딨어", "근데 너 어딨어?"), make("전", "전화 좀 해 줘."), make("뭐", "뭐 뭐 샀어?"), make("난", "난 좋아.")],
        ["어딨어", "전", "뭐"],
    )
    assert [(i.blank, i.full) for i in items] == [("어딨어", "어디 있어")]


def test_reductions_found_as_whole_words():
    assert [f["form"] for f in reductions.find(["근데, 전화했어?", "이게 뭐야"])] == ["근데", "이게"]


def test_speech_rate():
    assert challenges.syllables_per_minute("안녕하세요 hi!", 2.0) == 150
    assert challenges.syllables_per_minute("안녕", 0.0) == 0


def test_local_day_treats_stored_time_as_utc():
    utc = datetime(2026, 10, 25, 20, 0)
    assert local_day(utc) == utc.replace(tzinfo=UTC).astimezone().date()


@pytest.fixture
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    SQLModel.metadata.create_all(engine)

    def override():
        with Session(engine) as s:
            yield s

    app.dependency_overrides[get_session] = override
    yield TestClient(app)  # not entered as a context manager: startup would touch the real database
    app.dependency_overrides.clear()


def test_mission_goals_accumulate_and_count_once(client, monkeypatch):
    replies = iter([[0], [1, 9], [2], [2]])
    monkeypatch.setattr(
        "app.services.tutor.chat", lambda *a: tutor.Turn(reply_ko="네", reply_en="Yes", goals_done=next(replies))
    )
    chat = client.post("/api/tutor/sessions", json={"mission": "cafe"}).json()["session"]
    seen = [
        client.post(f"/api/tutor/sessions/{chat['id']}/turn", data={"text": "커피 주세요"}).json()["session"]["goals_done"]
        for _ in range(4)
    ]
    assert seen == ["0", "0,1", "0,1,2", "0,1,2"]
    assert client.get("/api/stats").json()["missions_done"] == 1
    assert next(m for m in client.get("/api/tutor/missions").json() if m["id"] == "cafe")["cleared"]


def test_home_plan_tracks_practice(client):
    def plan():
        return {s["key"]: (s["done"], s["goal"]) for s in client.get("/api/home").json()["plan"]}

    assert plan()["review"] == (0, 0) and plan()["challenge"] == (0, 1)
    client.post("/api/challenges/done", json={"kind": "quick", "score": 80})
    client.post("/api/vocab", json=[{"ko": "근데", "en": "but"}])
    assert plan()["review"] == (0, 1)
    client.post("/api/vocab/1/review", json={"grade": "good"})
    assert plan()["review"] == (1, 1) and plan()["challenge"] == (1, 1)
    assert client.get("/api/home").json()["streak"] == 1


def test_add_missing_columns_upgrades_old_database():
    engine = create_engine("sqlite://", poolclass=StaticPool)
    with engine.begin() as c:
        c.execute(text("CREATE TABLE chatsession (id INTEGER PRIMARY KEY, topic VARCHAR)"))
        c.execute(text("CREATE TABLE chatmessage (id INTEGER PRIMARY KEY, ko VARCHAR)"))
        c.execute(text("CREATE TABLE attempt (id INTEGER PRIMARY KEY, accuracy FLOAT)"))
        c.execute(text("INSERT INTO chatsession (topic) VALUES ('old')"))
    add_missing_columns(engine)
    add_missing_columns(engine)  # safe to run on every start
    with engine.begin() as c:
        assert c.execute(text("SELECT topic, mission FROM chatsession")).one() == ("old", "")


def _said(word, scores, phonemes=()):
    chars = speech.hangul_syllables(word)
    ph = [speech.Unit(j, s) for j, s in zip([j for c in chars for j in speech.jamo(c)], phonemes)]
    w = speech.WordScore(word, 70, "None", [speech.Unit(c, s) for c, s in zip(chars, scores)], ph)
    return speech.Assessment(word, 70, 90, 100, 70, [w])


def test_tips_follow_fixed_phonetics():
    assert "ㅈ in 지 is a plain consonant" in tips.feedback(_said("지연", [40, 90]))
    assert "he final ㄱ of 먹 moves onto 어" in tips.feedback(_said("먹어", [40, 90]))
    assert "Final ㅂ in 밥" in tips.feedback(_said("김밥", [90, 40], (90, 90, 90, 80, 80, 20)))
    assert tips.feedback(_said("김밥", [90, 95])).startswith("Clear and smooth")


def test_tips_cover_every_syllable_shape():
    for code in range(0xAC00, 0xD7A4):
        assert tips.feedback(_said(chr(code) + "아", [10, 90]))
        assert tips.feedback(_said(chr(code), [10]))


def _wav(seconds=0.35):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"\x01\x02" * int(16000 * seconds))
    return buf.getvalue()


def _server_event(body, kind="event"):
    """Server message with the same framing AWS uses."""
    name, payload = b":message-type", json.dumps(body).encode()
    headers = struct.pack("!B", len(name)) + name + struct.pack("!BH", 7, len(kind)) + kind.encode()
    prelude = struct.pack("!II", 16 + len(headers) + len(payload), len(headers))
    msg = prelude + struct.pack("!I", crc32(prelude)) + headers + payload
    return msg + struct.pack("!I", crc32(msg))


def _result(text, partial):
    return _server_event({"Transcript": {"Results": [{"IsPartial": partial, "Alternatives": [{"Transcript": text}]}]}})


@pytest.fixture
def fake_transcribe(monkeypatch):
    """A local WebSocket server that decodes our audio with botocore's own parser, then sends `replies`."""
    state = {"audio": b"", "replies": []}

    def handler(ws):
        while True:
            buf = transcribe.EventStreamBuffer()
            try:
                buf.add_data(ws.recv())
            except ConnectionClosed:
                return
            event = next(iter(buf))
            assert event.headers[":event-type"] == "AudioEvent"
            if not event.payload:
                break
            state["audio"] += event.payload
            if state.get("refuse"):
                break
        for r in state["replies"]:
            ws.send(r)

    with serve(handler, "127.0.0.1", 0, close_timeout=0.5) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        monkeypatch.setattr(transcribe, "_signed_url", lambda rate: f"ws://127.0.0.1:{server.socket.getsockname()[1]}")
        yield state
        server.shutdown()


def test_transcribe_sends_all_audio_and_joins_final_results(fake_transcribe):
    fake_transcribe["replies"] = [_result("어제", True), _result("어제 친구를", False), _result("만났어요", False)]
    assert transcribe.transcribe(_wav()) == "어제 친구를 만났어요"
    assert fake_transcribe["audio"] == b"\x01\x02" * 5600


def test_transcribe_reports_service_errors(fake_transcribe):
    fake_transcribe["replies"] = [_server_event({"Message": "Too many streams"}, "exception")]
    with pytest.raises(speech.SpeechError, match="Too many streams"):
        transcribe.transcribe(_wav())


def test_transcribe_explains_missing_permission(fake_transcribe):
    fake_transcribe["replies"] = [_server_event({"Message": "User x is not authorized to perform: y"}, "exception")]
    with pytest.raises(speech.SpeechError, match="iam-policy.json"):
        transcribe.transcribe(_wav())


def test_transcribe_reports_refusal_while_still_sending(fake_transcribe):
    fake_transcribe["refuse"] = True
    fake_transcribe["replies"] = [_server_event({"Message": "User x is not authorized to perform: y"}, "exception")]
    with pytest.raises(speech.SpeechError, match="iam-policy.json"):
        transcribe.transcribe(_wav(60))


def test_match_marks_words_that_did_not_come_through():
    a = match.compare("저는 어제 친구를 만났어요.", "저는 어재 친구 만났어요")  # 어재/어제 sound the same
    assert [(w.word, round(w.accuracy)) for w in a.words] == [("저는", 100), ("어제", 100), ("친구를", 67), ("만났어요.", 100)]
    assert "친구를" in match.feedback(a)
    assert "만났어요. Play" in match.feedback(match.compare("만났어요.", "네"))
    assert match.compare("안녕", "").pron_score == 0


def test_assess_falls_back_when_azure_rejects_the_key(client, monkeypatch):
    calls = []

    def rejected(*_):
        calls.append(1)
        raise speech.AzureUnavailable("401")

    monkeypatch.setattr("app.routers.pronunciation._azure_down", False)
    monkeypatch.setattr(speech, "assess", rejected)
    monkeypatch.setattr(transcribe, "transcribe", lambda wav: "안녕하세요")
    for _ in range(2):
        r = client.post("/api/pronunciation/assess", data={"reference_text": "안녕하세요"}, files={"audio": _wav()}).json()
    assert (r["method"], r["pron_score"]) == ("match", 100)
    assert len(calls) == 1  # a rejected key isn't retried for every line
    stats = client.get("/api/stats").json()
    assert stats["score_kind"] == "match" and stats["weak_units"] == []


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ("그래! 잘 가~", "그래! 잘 가"),
        ("(웃으며) 진짜?? 대박!!!", "진짜? 대박!"),
        ("아 웃겨 ㅋㅋㅋ", "아 웃겨"),
        ("먹었는데...", "먹었는데."),
        ("음… 글쎄 😂", "음. 글쎄"),
        ("ㅋㅋㅋ", "ㅋㅋㅋ"),
        ("돈까스 또? 진짜? 2+1이에요.", "돈까스 또? 진짜? 2+1이에요."),
    ],
)
def test_text_is_cleaned_before_speaking(text, said):
    assert tts.spoken(text) == said


def test_failed_synthesis_leaves_no_playable_file(tmp_path, monkeypatch):
    class Broken:
        def read(self):
            raise OSError("connection dropped")

    monkeypatch.setattr(tts.settings, "data_dir", tmp_path)
    tts.settings.audio_dir.mkdir()
    monkeypatch.setattr(tts, "polly", lambda: type("P", (), {"synthesize_speech": lambda self, **_: {"AudioStream": Broken()}})())
    with pytest.raises(OSError):
        tts.synthesize("안녕")
    assert not list(tts.settings.audio_dir.glob("*.mp3"))


def test_silent_recording_is_explained_to_the_learner(client, monkeypatch):
    monkeypatch.setattr("app.routers.pronunciation._azure_down", True)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(bytes(32000))
    r = client.post("/api/pronunciation/assess", data={"reference_text": "안녕"}, files={"audio": buf.getvalue()})
    assert r.status_code == 502 and r.json()["detail"].startswith("The recording was silent")


LOCAL = {"origin": "http://localhost:5173"}


def test_live_transcription(client, fake_transcribe):
    fake_transcribe["replies"] = [_result("진짜", True), _result("진짜 배고파", False)]
    with client.websocket_connect("/api/speech/live", headers=LOCAL) as ws:
        ws.send_bytes(b"\x01\x02" * 1600)
        ws.send_bytes(b"\x03\x04" * 1600)
        ws.send_text("end")
        assert ws.receive_json() == {"text": "진짜 배고파"}
    assert fake_transcribe["audio"] == b"\x01\x02" * 1600 + b"\x03\x04" * 1600


def test_live_failure_tells_the_client_to_upload(client, fake_transcribe):
    fake_transcribe["refuse"] = True
    fake_transcribe["replies"] = [_server_event({"Message": "User x is not authorized to perform: y"}, "exception")]
    with client.websocket_connect("/api/speech/live", headers=LOCAL) as ws:
        ws.send_bytes(b"\x01\x02" * 1600)
        assert ws.receive_json() == {"text": ""}


def test_live_stops_when_the_learner_leaves(client, fake_transcribe):
    with client.websocket_connect("/api/speech/live", headers=LOCAL) as ws:
        ws.send_bytes(b"\x01\x02" * 1600)


@pytest.mark.parametrize("headers", [{"origin": "https://evil.example"}, {}])
def test_live_rejects_other_websites(client, headers):
    with pytest.raises(WebSocketDisconnect), client.websocket_connect("/api/speech/live", headers=headers):
        pass


def test_live_skipped_when_azure_scores(client, monkeypatch):
    monkeypatch.setattr("app.routers.pronunciation.azure_scoring", lambda: True)
    with client.websocket_connect("/api/speech/live?purpose=score", headers=LOCAL) as ws, pytest.raises(WebSocketDisconnect):
        ws.receive_json()


def test_live_transcript_is_used_instead_of_transcribing_again(client, monkeypatch):
    monkeypatch.setattr("app.routers.pronunciation._azure_down", True)
    monkeypatch.setattr(transcribe, "transcribe", lambda wav: pytest.fail("transcribed twice"))
    monkeypatch.setattr(challenges, "retell_feedback", lambda *a: pytest.fail("only round 1 gets feedback"))
    r = client.post("/api/pronunciation/assess", data={"reference_text": "안녕", "heard": "안녕"}, files={"audio": _wav()})
    assert r.json()["pron_score"] == 100
    r = client.post("/api/challenges/retell", data={"topic": "x", "round": 2, "text": "안녕하세요"}, files={"audio": _wav(2)})
    assert r.json()["rate"] == 150
