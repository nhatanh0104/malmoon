export function Finish({ title, children, again }: { title: string; children: React.ReactNode; again: () => void }) {
  return (
    <div className="finish">
      <h2>{title}</h2>
      {children}
      <button className="btn" onClick={again}>Play again</button>
    </div>
  )
}
