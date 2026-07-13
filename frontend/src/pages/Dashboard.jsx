import "./Dashboard.css"

const COULEURS = {
  FAIBLE: "#3FA675",
  MODERE: "#C8961E",
  ELEVE: "#D97A2B",
  CRITIQUE: "#C0392B"
}

const RAYON = 54
const CIRCONFERENCE = 2 * Math.PI * RAYON

function Dashboard({ statistiques }) {
  if (!statistiques) {
    return (
      <div className="dashboard">
        <h2 className="dash-titre">Tableau de bord</h2>
        <p className="dash-sous-titre">Chargement des indicateurs...</p>
      </div>
    )
  }

  const {
    total_clients = 0,
    critiques = 0,
    eleves = 0,
    moderes = 0,
    faibles = 0,
    en_attente_validation = 0,
    analyses_effectuees = 0
  } = statistiques

  const repartition = [
    { nom: "Faible", valeur: faibles, couleur: COULEURS.FAIBLE },
    { nom: "Modéré", valeur: moderes, couleur: COULEURS.MODERE },
    { nom: "Élevé", valeur: eleves, couleur: COULEURS.ELEVE },
    { nom: "Critique", valeur: critiques, couleur: COULEURS.CRITIQUE }
  ].filter(d => d.valeur > 0)

  const totalAnalyses = repartition.reduce((s, d) => s + d.valeur, 0)

  // Découpe le cercle en arcs proportionnels
  let offset = 0
  const arcs = repartition.map(d => {
    const part = d.valeur / totalAnalyses
    const longueur = part * CIRCONFERENCE
    const arc = {
      ...d,
      dash: `${longueur - 2} ${CIRCONFERENCE - longueur + 2}`,
      decalage: -offset
    }
    offset += longueur
    return arc
  })

  const nonAnalyses = Math.max(total_clients - analyses_effectuees, 0)
  const avancement = [
    { nom: "Analysés", valeur: analyses_effectuees, couleur: "#4A7FB5" },
    { nom: "En attente conseiller", valeur: en_attente_validation, couleur: "#C8961E" },
    { nom: "Non traités", valeur: nonAnalyses, couleur: "#5B6B7C" }
  ]
  const maxAvancement = Math.max(...avancement.map(d => d.valeur), 1)

  return (
    <div className="dashboard">
      <h2 className="dash-titre">Tableau de bord</h2>
      <p className="dash-sous-titre">
        Portefeuille suivi et niveaux de fragilité détectés
      </p>

      <div className="dash-cartes">
        <div className="carte-stat" style={{ "--accent": "#4A7FB5" }}>
          <div className="valeur">{total_clients}</div>
          <div className="libelle">Clients suivis</div>
        </div>
        <div className="carte-stat" style={{ "--accent": COULEURS.CRITIQUE }}>
          <div className="valeur">{critiques}</div>
          <div className="libelle">Risque critique</div>
        </div>
        <div className="carte-stat" style={{ "--accent": COULEURS.ELEVE }}>
          <div className="valeur">{eleves}</div>
          <div className="libelle">Risque élevé</div>
        </div>
        <div className="carte-stat" style={{ "--accent": "#8E6BB5" }}>
          <div className="valeur">{en_attente_validation}</div>
          <div className="libelle">En attente conseiller</div>
        </div>
      </div>

      <div className="dash-grille">

        <div className="panneau">
          <h3>Répartition par niveau de risque</h3>

          {totalAnalyses === 0 ? (
            <div className="panneau-vide">
              <strong>Aucune analyse pour l'instant</strong>
              Lancez une analyse depuis l'onglet Clients.
            </div>
          ) : (
            <>
              <div className="anneau">
                <svg viewBox="0 0 140 140" width="190" height="190">
                  <circle
                    cx="70" cy="70" r={RAYON}
                    fill="none"
                    stroke="rgba(255,255,255,0.06)"
                    strokeWidth="16"
                  />
                  {arcs.map((a, i) => (
                    <circle
                      key={i}
                      cx="70" cy="70" r={RAYON}
                      fill="none"
                      stroke={a.couleur}
                      strokeWidth="16"
                      strokeDasharray={a.dash}
                      strokeDashoffset={a.decalage}
                      transform="rotate(-90 70 70)"
                      strokeLinecap="butt"
                    />
                  ))}
                  <text x="70" y="66" className="anneau-chiffre">{totalAnalyses}</text>
                  <text x="70" y="84" className="anneau-legende">
                    {totalAnalyses > 1 ? "analyses" : "analyse"}
                  </text>
                </svg>
              </div>

              <div className="legende">
                {repartition.map((d, i) => (
                  <span key={i}>
                    <i style={{ background: d.couleur }}></i>
                    {d.nom}
                    <b>{d.valeur}</b>
                  </span>
                ))}
              </div>
            </>
          )}
        </div>

        <div className="panneau">
          <h3>Avancement du traitement</h3>
          <div className="barres">
            {avancement.map((d, i) => (
              <div className="barre-ligne" key={i}>
                <div className="barre-tete">
                  <span>{d.nom}</span>
                  <b>{d.valeur}</b>
                </div>
                <div className="barre-piste">
                  <div
                    className="barre-remplissage"
                    style={{
                      width: `${(d.valeur / maxAvancement) * 100}%`,
                      background: d.couleur
                    }}
                  ></div>
                </div>
              </div>
            ))}
          </div>
          <p className="barres-note">
            {analyses_effectuees === 0
              ? "Aucun client n'a encore été analysé."
              : `${analyses_effectuees} client${analyses_effectuees > 1 ? "s" : ""} sur ${total_clients} analysé${analyses_effectuees > 1 ? "s" : ""}.`}
          </p>
        </div>

      </div>
    </div>
  )
}

export default Dashboard