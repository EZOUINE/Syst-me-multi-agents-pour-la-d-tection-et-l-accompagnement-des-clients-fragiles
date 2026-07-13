import ScoreCard from "../components/ScoreCard"

const LIBELLES = {
  solde_negatif: "Solde négatif",
  decouvert_recurrent: "Découvert récurrent",
  solde_faible_fin_mois: "Solde faible en fin de mois",
  absence_salaire: "Absence de salaire",
  domiciliation_transferee: "Domiciliation transférée",
  baisse_salaire: "Baisse de salaire",
  credits_impayes: "Crédits impayés",
  taux_endettement_eleve: "Taux d'endettement élevé",
  multi_credits: "Multi-crédits",
  absence_epargne: "Absence d'épargne",
  epargne_transferee: "Épargne transférée",
  aucune_capacite_epargne: "Aucune capacité d'épargne",
  retraits_gab_excessifs: "Retraits GAB excessifs",
  rejets_prelevements: "Rejets de prélèvements",
  frais_bancaires_eleves: "Frais bancaires élevés",
  incidents_paiement: "Incidents de paiement"
}

function ResultatAnalyse({ resultat, loading }) {
  if (loading) {
    return (
      <div className="resultat-loading">
        <div className="spinner"></div>
        <p>Analyse en cours. Les agents examinent les relevés et consultent Creditinfo.</p>
      </div>
    )
  }

  if (!resultat) {
    return (
      <div className="resultat">
        <h2>Résultat de l'analyse</h2>
        <div className="aucun-rapport">
          Sélectionnez un client dans l'onglet Clients pour lancer une analyse.
        </div>
      </div>
    )
  }

  const triggers = resultat.triggers_detectes || []
  const clientSain = triggers.length === 0

  return (
    <div className="resultat">
      <h2>Résultat de l'analyse</h2>
      <p className="sous-titre">
        {resultat.client_id} — {triggers.length} signal{triggers.length > 1 ? "aux" : ""} de fragilité
      </p>

      <div className="resultat-header">
        <ScoreCard
          score={resultat.score_fragilite}
          niveau={resultat.niveau_risque}
        />

        <div className="triggers-card">
          <h3>Signaux détectés</h3>
          {clientSain ? (
            <p>Aucun signal de fragilité détecté sur les six derniers mois.</p>
          ) : (
            <ul>
              {triggers.map((trigger, index) => (
                <li key={index} className="trigger-item">
                  {LIBELLES[trigger] || trigger}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {resultat.rapport && resultat.rapport !== "Erreur" && (
        <div className="section-card">
          <h3>Rapport financier</h3>
          <pre className="rapport-texte">{resultat.rapport}</pre>
        </div>
      )}

      {clientSain ? (
        <div className="section-card">
          <h3>Suite à donner</h3>
          <div className="client-sain">
            Client sain — aucun accompagnement nécessaire.
            Le dossier est transmis au conseiller pour information, sans courrier au client.
          </div>
        </div>
      ) : (
        resultat.mail &&
        resultat.mail !== "Erreur" &&
        resultat.mail.trim() !== "" && (
          <div className="section-card">
            <h3>Courrier proposé au client</h3>
            <pre className="mail-texte">{resultat.mail}</pre>
          </div>
        )
      )}

      {resultat.evaluation && (
        <div className="section-card">
          <h3>Contrôle qualité</h3>
          <p className="eval-ligne">
            Score global
            <b>{resultat.evaluation.score_global}/10</b>
          </p>
          <p className="eval-ligne">
            Statut
            <b className={
              resultat.evaluation.statut === "VALIDE"
                ? "eval-valide"
                : "eval-insuffisant"
            }>
              {resultat.evaluation.statut}
            </b>
          </p>
          <p className="eval-commentaire">{resultat.evaluation.commentaire}</p>
        </div>
      )}
    </div>
  )
}

export default ResultatAnalyse