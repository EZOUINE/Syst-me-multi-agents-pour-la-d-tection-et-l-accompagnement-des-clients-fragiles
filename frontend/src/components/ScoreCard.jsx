function ScoreCard({ score, niveau }) {
  const couleurs = {
    CRITIQUE: "#e74c3c",
    ELEVE: "#e67e22",
    MODERE: "#f1c40f",
    FAIBLE: "#2ecc71"
  }

  return (
    <div className="score-card">
      <h3>Score de fragilite</h3>
      <div
        className="score-cercle"
        style={{ borderColor: couleurs[niveau] }}
      >
        <span className="score-valeur">{score}</span>
        <span className="score-total">/100</span>
      </div>
      <p
        className="niveau-badge"
        style={{ backgroundColor: couleurs[niveau] }}
      >
        {niveau}
      </p>
    </div>
  )
}

export default ScoreCard