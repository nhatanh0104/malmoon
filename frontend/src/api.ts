export type Voice = 'a' | 'b'
export type Line = { speaker: string; ko: string; en: string }
export type Vocab = { ko: string; en: string; example: string }
export type Grammar = { pattern: string; explanation: string; example: string }
export type SpokenForm = { form: string; full: string; note: string }
export type Question = { q: string; options: string[]; answer: number }
export type LessonBody = {
  title: string
  title_en: string
  situation: string
  lines: Line[]
  vocab: Vocab[]
  grammar: Grammar[]
  source_url: string
  /** Missing on lessons made before these existed. */
  spoken?: SpokenForm[]
  questions?: Question[]
}
export type Lesson = { id: number; day: string; kind: 'dialogue' | 'article' | 'drill'; title: string; body: LessonBody }

export type Unit = { text: string; score: number }
export type WordScore = { word: string; accuracy: number; error_type: string; syllables: Unit[]; phonemes: Unit[] }
export type Attempt = {
  id: number
  reference_text: string
  recognized_text: string
  accuracy: number
  fluency: number
  completeness: number
  pron_score: number
  words: WordScore[]
  feedback: string
  /** azure: pronunciation scores by syllable. match: share of words speech recognition understood. */
  method: 'azure' | 'match'
}

export type Card = { id: number; ko: string; en: string; example: string; due: string; reps: number; interval: number }
export type ChatMsg = { id: number; role: 'user' | 'assistant'; ko: string; en: string; correction: string; corrected_ko: string }
export type ChatSession = { id: number; topic: string; mission: string; goals_done: string; created_at: string }
export type Mission = {
  id: string
  title: string
  title_ko: string
  level: number
  scene: string
  goals: string[]
  phrases: string[]
  voice: Voice
  cleared: boolean
}
export type Suggestion = { ko: string; en: string }

export type Register = 'casual' | 'polite' | 'any'
export type Phrase = {
  ko: string
  en: string
  register: Register
  example: string
  example_en: string
  note: string
  category: string
  saved: boolean
}
export type Category = { key: string; ko: string; en: string; about: string }

export type StepKey = 'listen' | 'shadow' | 'challenge' | 'talk' | 'review'
export type Home = {
  plan: { key: StepKey; done: number; goal: number }[]
  streak: number
  week: { day: string; active: boolean }[]
  today: string
  phrases: Phrase[]
}

export type DictationItem = { ko: string; en: string; blank: string; full: string; note: string }
export type QuickPrompt = { ko: string; en: string; who: string; casual: boolean }
export type QuickResult = { heard: string; works: boolean; comment: string; natural_ko: string; natural_en: string }
export type RetellResult = {
  heard: string
  rate: number
  feedback: { comment: string; better_ko: string; better_en: string; chunks: Suggestion[] } | null
}

export type Stats = {
  timeline: { day: string; attempts: number; pron: number; accuracy: number; fluency: number }[]
  score_kind: Attempt['method']
  weak_units: { unit: string; kind: string; count: number; avg_score: number; words: string[] }[]
  streak: number
  challenges: { kind: 'dictation' | 'quick' | 'retell'; count: number; best: number }[]
  missions_done: number
  total_attempts: number
  cards_total: number
  cards_due: number
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, init)
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(typeof body.detail === 'string' ? body.detail : `${res.status} ${res.statusText}`)
  }
  return res.json()
}

const json = (body: unknown): RequestInit => ({
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(body),
})

/** Percent of natural speed; the backend generates each one, so there's no stretching in the browser. */
export type Speed = 75 | 80 | 100 | 120
export const ttsUrl = (text: string, speed: Speed = 100, voice: Voice = 'a') =>
  `/api/tts?text=${encodeURIComponent(text)}&speed=${speed}&voice=${voice}`

const form = (fields: Record<string, string | Blob | undefined>): RequestInit => {
  const fd = new FormData()
  for (const [k, v] of Object.entries(fields)) {
    if (v instanceof Blob) fd.append(k, v, 'speech.wav')
    else if (v !== undefined) fd.append(k, v)
  }
  return { method: 'POST', body: fd }
}

export type Spoken = { audio?: Blob; text?: string }

export const api = {
  today: () => req<Lesson>('/lessons/today'),
  newLesson: (kind: 'dialogue' | 'article') => req<Lesson>(`/lessons/new?kind=${kind}`, { method: 'POST' }),
  lessons: () => req<Lesson[]>('/lessons'),
  lesson: (id: number) => req<Lesson>(`/lessons/${id}`),

  assess: (wav: Blob, reference: string, lessonId?: number, heard?: string) =>
    req<Attempt>(
      '/pronunciation/assess',
      form({ audio: wav, reference_text: reference, lesson_id: lessonId?.toString(), heard }),
    ),

  home: () => req<Home>('/home'),
  phrases: () => req<{ categories: Category[]; phrases: Phrase[] }>('/phrases'),

  dictation: () => req<DictationItem[]>('/challenges/dictation', { method: 'POST' }),
  quick: () => req<QuickPrompt[]>('/challenges/quick', { method: 'POST' }),
  quickAnswer: (p: QuickPrompt, input: Spoken) =>
    req<QuickResult>('/challenges/quick/answer', form({ prompt_ko: p.ko, who: p.who, casual: String(p.casual), ...input })),
  retell: (topic: string, round: number, audio: Blob, heard?: string) =>
    req<RetellResult>('/challenges/retell', form({ topic, round: String(round), audio, text: heard })),
  done: (kind: 'listen' | 'roleplay' | 'dictation' | 'quick' | 'retell', score: number) =>
    req<{ ok: boolean }>('/challenges/done', json({ kind, score })),

  addCards: (cards: Vocab[], source = '') =>
    req<{ added: number; skipped: number }>('/vocab', json(cards.map((c) => ({ ...c, source })))),
  dueCount: () => req<number>('/vocab/due/count'),
  dueCards: () => req<Card[]>('/vocab/due'),
  review: (id: number, grade: string) => req<Card>(`/vocab/${id}/review`, json({ grade })),

  missions: () => req<Mission[]>('/tutor/missions'),
  suggest: (id: number) => req<Suggestion[]>(`/tutor/sessions/${id}/suggest`, { method: 'POST' }),
  newChat: (input: { topic?: string; mission?: string }) => req<{ session: ChatSession; messages: ChatMsg[] }>('/tutor/sessions', json(input)),
  chats: () => req<ChatSession[]>('/tutor/sessions'),
  chat: (id: number) => req<{ session: ChatSession; messages: ChatMsg[] }>(`/tutor/sessions/${id}`),
  turn: (id: number, input: Spoken) =>
    req<{ session: ChatSession; user: ChatMsg; assistant: ChatMsg }>(`/tutor/sessions/${id}/turn`, form({ ...input })),

  stats: () => req<Stats>('/stats'),
  drill: () => req<Lesson>('/stats/drill', { method: 'POST' }),
}
