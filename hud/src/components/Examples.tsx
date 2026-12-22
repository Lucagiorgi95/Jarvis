const EXAMPLES = [
  'Imposta un timer di 10 minuti per la pasta',
  'Ricordami di chiamare Marco alle 18',
  'Quanto fa il 18 per cento di 250?',
  'Quanta memoria sto usando?',
]

export function Examples({ onPick }: { onPick: (text: string) => void }) {
  return (
    <div className="examples">
      {EXAMPLES.map((text) => (
        <button
          key={text}
          type="button"
          onClick={() => {
            onPick(text)
          }}
        >
          {text}
        </button>
      ))}
    </div>
  )
}
