# 🚇 malmoon · 말문

**Get your Korean speaking unstuck.** Listen, shadow, react fast, and talk your way through everyday Seoul.

*말문이 트이다* (literally "the gate of speech opens") is what Koreans say when someone finally starts talking freely.
malmoon is a personal, self-hosted practice app built to get you there:

- 🎧 **Listen first:** two-voice conversations you hear before you read, with the contractions and fillers people really use
- 🎤 **Speak a lot:** shadowing with instant feedback, timed challenges, and 12 role-play missions
- 💬 **Learn what people say:** about 110 hand-written reactions, fillers, everyday chunks, slang and KakaoTalk shorthand,
  each marked for who you can say it to
- 🗺️ **Follow the route:** a 20-minute daily plan drawn as a Seoul subway line

It's made for one learner running it on their own computer: there are no accounts or logins, so don't expose it to the internet.

![Home: today's route as a subway line](docs/home.png)

| Shadowing with feedback | A role-play mission |
|---|---|
| ![Shadowing a line, with a tip for the missed word](docs/shadowing.png) | ![A role-play with a corrected sentence](docs/mission.png) |

[Watch the 1-minute walkthrough](docs/demo.mp4) (with sound and captions). It runs against the real services; the learner's voice in it is synthetic.

## Does it teach correctly?
The LLM explained Korean pronunciation wrongly in testing, so malmoon's tips come from hand-written sound rules
(`backend/app/services/sounds.py`), and the LLM never explains how to make a sound. The first version of those rules looked only at spelling,
and testing showed it only got simple linking right (먹어 [머거]). Before and after:

| Test | Before | After |
|---|---|---|
| Tip names the sound change (43 words, such as 국립 [궁닙]) | 4 | **40** |
| No sound change claimed for a plain word (8 words) | 8 | **8** |
| Tutor leaves a good sentence alone (20 sentences × 3 runs) | 23 / 60 | **56 / 60** |
| Tutor fixes a real mistake (20 sentences × 3 runs) | 41 / 60 | **52 / 60** |

How to read these numbers:
- The 43 words were written after the rules and scored once. The three misses (콩잎, 성과, 눈빛) have since been added to the word list, so the
  script now prints 43/43.
- For the tutor, checking grammar is now a separate step from replying. Its prompt was tuned on other sentences (`tutor_dev.tsv`). One filter, for
  corrections that only add an optional particle, was added after a first look at the test sentences.
- The rules also match 348 of 358 examples from the official Standard Pronunciation rules (표준 발음법), as copied on
  [Wiktionary](https://ko.wiktionary.org/wiki/부록:표준어_규정). The word list was built partly from those examples, so that shows coverage, not
  accuracy on new words. A few of the ten misses look like typos in the copy.
- **Not yet checked by a Korean speaker.** The expected answers follow the published rules, but no native speaker has reviewed them.
- Known limits: compounds that tense or gain a ㄴ unpredictably need to be in the word list, and sound changes across spaces aren't handled.

```bash
cd backend
uv run python -m evals.tips_eval                 # no cloud calls
uv run python -m evals.tips_eval --old a28a995   # the tips before the fix
uv run python -m evals.tutor_eval test 3         # 120 billable Bedrock calls; add --old for the original prompt
uv run python -m evals.review_sheet              # writes evals/review.csv for a Korean speaker to fill in
```

## Built with
- **Backend:** FastAPI + SQLite (`backend/`)
- **Frontend:** React + Vite (`frontend/`)
- **Cloud:** Mistral Large 3 on Bedrock via the Converse API (lessons, tutor, feedback; any Bedrock model can be swapped in via `.env`) · Amazon Polly (two Korean voices) ·
  Amazon Transcribe (speech-to-text) · optionally Azure Speech (pronunciation scores by syllable)

## One-time setup

### 1. AWS (Bedrock, Polly, Transcribe)
1. IAM → create a user `korean-coach` (any name works, or reuse one), attach an inline policy from `iam-policy.json`, and create an access key.
2. `aws configure --profile korean-coach` (region `ap-northeast-1`, or any region where Bedrock serves your chosen model).
3. The default model is **Mistral Large 3** (picked after a Korean quality test; see the comments in `.env.example`).
   Mistral is among the providers AWS lists as eligible for promotional credits, but check your own credit terms.
4. To try another model, set `MODEL_FAST` / `MODEL_SMART` to any Bedrock model or inference-profile ID.

### 2. Azure (optional, free)
Without Azure, shadowing shows which words were understood. That tells you whether you got through, but speech recognition guesses
from context, so it can miss a weak accent. Azure adds scores and tips by syllable, plus the weak-sound drill.

portal.azure.com → *Create a resource* → **Speech** → pricing tier **Free F0**, region e.g. `koreacentral`.
Copy *Key 1* and the region.

### 3. Config
```bash
cd backend
cp .env.example .env   # then fill in AWS_PROFILE=korean-coach, LEVEL, and optionally AZURE_SPEECH_KEY + AZURE_SPEECH_REGION
uv run python -m app.scripts.check_services   # every line should say [ok]; Azure is optional
```

## Run
```bash
# terminal 1
cd backend && uv run uvicorn app.main:app --reload --port 8000
# terminal 2
cd frontend && npm install && npm run dev
```
Open http://localhost:5173 and allow microphone access.

## Daily flow
**홈 Home** shows today's route: five stops, about 20 minutes.
1. **수업 Lesson:** hear a two-voice conversation before reading it, then understand it, shadow it with feedback, and act out one part
   from English cues. Sundays bring a simplified real news article.
2. **도전 Challenge:** *Quick reply* (answer within 6 seconds), *Catch the sound* (fill in the reduced word),
   or *60 · 45 · 30* (tell the same story three times, faster each time).
3. **대화 Talk:** 12 role-play missions with goals, or free talk. Replies are audio first; tap to see the text. *I'm stuck* gives ideas.
4. **표현 Phrases:** reactions, fillers, contractions, everyday chunks, slang and KakaoTalk shorthand, each marked for who you can say it to.
5. **복습 Review:** due cards. New cards are heard first; later you say them from English.
6. **기록 Progress:** streak, challenge bests, pronunciation trend, and (with Azure) a drill for the sounds you miss most.

## Why it works this way
The evidence is mostly from small studies of English learners, so treat it as good direction rather than proof.
- **Shadowing** seems to help fluency, rhythm and being understood, less clearly individual sounds
  ([systematic review of 44 studies, MSc thesis](https://ora.ox.ac.uk/objects/uuid:3104cae1-3a6b-400a-b173-de44384238d2)). So: melody first, sounds second.
- **Retelling under shrinking time (4/3/2)** builds fluency but not accuracy
  ([Tran & Saito 2021](https://discovery.ucl.ac.uk/10128571/1/LTR2021.pdf)). So: corrections come after round one, before you repeat.
- **Connected speech** is where learners' listening breaks down
  ([Liang, Oxford thesis](https://ora.ox.ac.uk/objects/uuid:9f2935a0-8878-4b4d-bce5-38dc1209d16a/files/d12579s923)), and in a Korean
  speech corpus the short forms 그니까/근까/그까 made up about 77% of uses of 그러니까
  ([전영옥 2017](https://www.kci.go.kr/kciportal/ci/sereArticleSearch/ciSereArtiView.kci?sereArticleSearchBean.artiId=ART002304116)). So: *Catch the sound*.
- **Being prompted to fix your own sentence** beats just hearing it corrected
  ([Lyster & Saito 2010](https://www.cambridge.org/core/product/4999EE1C8379B2BF026B148EAF373CA1)). So: *Say it the better way*.
- **Spaced retrieval** strongly beats cramming ([meta-analysis, g = 0.74](https://link.springer.com/10.1007/s10648-020-09572-8)). So: Review.
- **Set phrases** go with sounding more proficient, though evidence that teaching them causes fluency is mixed
  ([replication call](https://www.cambridge.org/core/product/8D7676F9CA677D380F6B3870CE20DA9F)). So: whole phrases, not word lists.

Some of the slang was checked against [KChingu's 2026 guide](https://kchingu.net/ko/posts/top5-korean-slang-2026/). It dates fast, so revisit
`backend/app/services/phrases.py` now and then.

## Tests
`cd backend && uv run pytest`

## Costs (rough, for one person)
Each lesson or tutor turn is a few thousand tokens (see Bedrock pricing for Mistral Large 3).
Polly neural costs about $16 per 1M characters, and audio is cached on disk. Transcribe is billed by the second of audio, with 60 free minutes
a month for the first 12 months ([pricing](https://aws.amazon.com/transcribe/pricing/)). Azure F0 includes 5 hours/month free.

## License
[MIT](LICENSE)
