/** Each area of the app is a subway line with its own colour (see [data-line] in index.css). */
export type Tab = 'home' | 'lesson' | 'talk' | 'challenge' | 'phrases' | 'review' | 'progress'

export const STATIONS: { key: Tab; ko: string; en: string }[] = [
  { key: 'home', ko: '홈', en: 'Home' },
  { key: 'lesson', ko: '수업', en: 'Lesson' },
  { key: 'talk', ko: '대화', en: 'Talk' },
  { key: 'challenge', ko: '도전', en: 'Challenge' },
  { key: 'phrases', ko: '표현', en: 'Phrases' },
  { key: 'review', ko: '복습', en: 'Review' },
  { key: 'progress', ko: '기록', en: 'Progress' },
]
