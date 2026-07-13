import { useState, useEffect } from "react"
import { getHistoriqueTous, validerMail } from "../services/api"
import "./VueConseiller.css"

const PAR_PAGE = 5

function VueConseiller({ clients }) {
  const [rapports, setRapports] = useState([])
  const [onglet, setOnglet] = useState("a_traiter")
  const [ouvert, setOuvert] = useState(null)
  const [refusEnCours, setRefusEnCours] = useState(null)
  const [motifRefus, setMotifRefus] = useState("")
  const [message, setMessage] = useState("")
  const [enCours, setEnCours] = useState(false)
  const [page, setPage] = useState(1)
  const [correction, setCorrection] = useState("aucune")

  useEffect(() => { charger() }, [])
  useEffect(() => { setPage(1); setOuvert(null) }, [onglet])

  const charger = () => {
    getHistoriqueTous()
      .then(data => setRapports(data))
      .catch(err => console.error("Rapports :", err))
  }

  const aTraiter = rapports.filter(r => r.statut === "en_attente_validation")
  const traites = rapports.filter(r => r.statut !== "en_attente_validation")

  const liste = onglet === "a_traiter" ? aTraiter : traites
  const nbPages = Math.max(Math.ceil(liste.length / PAR_PAGE), 1)
  const visibles = liste.slice((page - 1) * PAR_PAGE, page * PAR_PAGE)

  const nomClient = (id) => {
    const c = clients.find(c => c.client_id === id)
    return c ? `${c.prenom} ${c.nom}` : id
  }

  const valider = async (clientId) => {
    setEnCours(true)
    try {
      await validerMail({
        client_id: clientId,
        conseiller_nom: "Conseiller AWB",
        decision: "valide"
      })
      setMessage("Dossier validé. Le courrier a été transmis au client.")
      setOuvert(null)
      charger()
    } catch (err) {
      setMessage("La validation a échoué. Réessayez dans un instant.")
    } finally {
      setEnCours(false)
    }
  }

  const refuser = async (clientId) => {
    if (!motifRefus.trim()) {
      setMessage("Précisez le motif du refus pour que l'analyse soit relancée.")
      return
    }
    setEnCours(true)
    try {
      const reponse = await validerMail({
        client_id: clientId,
        conseiller_nom: "Conseiller AWB",
        decision: "refuse",
        motif_refus: motifRefus,
        correction: correction
      })
      setMessage(
        reponse.correction_appliquee
          ? `Données corrigées : ${reponse.correction_appliquee}. L'analyse a été refaite.`
          : "Dossier refusé. L'analyse a été relancée."
      )
      setRefusEnCours(null)
      setMotifRefus("")
      setCorrection("aucune")
      setOuvert(null)
      charger()
    } catch (err) {
      setMessage("Le refus n'a pas pu être enregistré. Réessayez dans un instant.")
    } finally {
      setEnCours(false)
    }
  }

  return (
    <div className="conseiller">
      <h2>Espace conseiller</h2>
      <p className="sous-titre">
        Dossiers préparés par le système, en attente de votre décision
      </p>

      <div className="onglets">
        <button
          className={onglet === "a_traiter" ? "actif" : ""}
          onClick={() => setOnglet("a_traiter")}
        >
          À traiter
          {aTraiter.length > 0 && <b>{aTraiter.length}</b>}
        </button>
        <button
          className={onglet === "traites" ? "actif" : ""}
          onClick={() => setOnglet("traites")}
        >
          Historique
        </button>
      </div>

      {message && <div className="message-succes">{message}</div>}

      {liste.length === 0 ? (
        <div className="aucun-rapport">
          {onglet === "a_traiter"
            ? "Aucun dossier en attente. Tout est traité."
            : "Aucune décision enregistrée pour l'instant."}
        </div>
      ) : (
        <>
          <div className="dossiers">
            {visibles.map((r, i) => {
              const estOuvert = ouvert === r
              const enRefus = refusEnCours === r
              const sain = !r.mail || r.mail.trim() === ""

              return (
                <div className={`dossier ${estOuvert ? "ouvert" : ""}`} key={i}>
                  <div className="dossier-entete">
                    <div className="dossier-identite">
                      <h3>{nomClient(r.client_id)}</h3>
                      <span className="dossier-meta">
                        {r.client_id} · {r.date || "date inconnue"}
                      </span>
                    </div>

                    <div className="dossier-droite">
                      <span className={`statut-badge ${
                        r.statut === "valide" ? "statut-valide" :
                        r.statut === "refuse" ? "statut-refuse" :
                        "statut-attente"
                      }`}>
                        {r.statut === "valide" ? "Validé" :
                         r.statut === "refuse" ? "Refusé" : "En attente"}
                      </span>
                      <button
                        className="btn-voir"
                        onClick={() => setOuvert(estOuvert ? null : r)}
                      >
                        {estOuvert ? "Replier" : "Ouvrir"}
                      </button>
                    </div>
                  </div>

    {estOuvert && (
                    <div className="dossier-corps">

                      <div className="bloc-interne">
                        <div className="bloc-etiquette">
                          <span>Analyse interne</span>
                          <small>Ne sera pas transmis au client</small>
                        </div>
                        <pre className="rapport-texte">{r.rapport}</pre>
                      </div>

                      {sain ? (
                        <div className="bloc-interne">
                          <div className="bloc-etiquette">
                            <span>Suite à donner</span>
                          </div>
                          <div className="client-sain">
                            Client sain — aucun signal de fragilité.
                            Aucun courrier n'est nécessaire, le dossier peut être clos.
                          </div>
                        </div>
                      ) : (
                        <div className="bloc-courrier">
                          <div className="courrier-entete">
                            <div>
                              <span className="courrier-titre">Courrier au client</span>
                              <small>Sera envoyé après validation</small>
                            </div>
                            <span className="courrier-destinataire">
                              À : {nomClient(r.client_id)}
                            </span>
                          </div>
                          <pre className="mail-texte">{r.mail}</pre>
                        </div>
                      )}

                      {r.motif_refus && (
                        <div className="bloc-interne">
                          <div className="bloc-etiquette">
                            <span>Motif du refus précédent</span>
                          </div>
                          <div className="motif-archive">{r.motif_refus}</div>
                        </div>
                      )}

                      {r.statut === "en_attente_validation" && (
                        <div className="dossier-decision">
                          {!enRefus ? (
                            <div className="rapport-actions">
                              <button
                                className="btn-valider"
                                onClick={() => valider(r.client_id)}
                                disabled={enCours}
                              >
                                {enCours ? "Envoi en cours" : sain ? "Clore le dossier" : "Valider et envoyer"}
                              </button>
                              <button
                                className="btn-refuser"
                                onClick={() => setRefusEnCours(r)}
                                disabled={enCours}
                              >
                                Refuser
                              </button>
                            </div>
                          ) : (
                           <div className="refus-motif">
                              <label htmlFor="correction">
                                Que constatez-vous que le système ignore ?
                              </label>
                              <select
                                id="correction"
                                value={correction}
                                onChange={e => setCorrection(e.target.value)}
                              >
                                <option value="aucune">
                                  Rien à corriger — le dossier est mal formulé
                                </option>
                                <option value="impayes_regularises">
                                  Le client a régularisé ses impayés
                                </option>
                                <option value="credits_soldes">
                                  Le client a soldé ses crédits à la consommation
                                </option>
                              </select>

                              <label htmlFor="motif">Précisions</label>
                              <textarea
                                id="motif"
                                value={motifRefus}
                                onChange={e => setMotifRefus(e.target.value)}
                                placeholder="Exemple : justificatif de régularisation reçu le 3 juillet."
                                rows={3}
                              />

                              {correction !== "aucune" && (
                                <p className="refus-avertissement">
                                  Les données Creditinfo seront corrigées, puis l'analyse
                                  refaite sur cette base.
                                </p>
                              )}

                              <div className="refus-actions">
                                <button
                                  className="btn-refuser"
                                  onClick={() => refuser(r.client_id)}
                                  disabled={enCours}
                                >
                                  {enCours ? "Analyse en cours" : "Confirmer le refus"}
                                </button>
                                <button
                                  className="btn-voir"
                                  onClick={() => {
                                    setRefusEnCours(null)
                                    setMotifRefus("")
                                    setCorrection("aucune")
                                  }}
                                  disabled={enCours}
                                >
                                  Annuler
                                </button>
                              </div>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )
            })}
          </div>

          {nbPages > 1 && (
            <div className="pagination">
              <button
                onClick={() => setPage(p => p - 1)}
                disabled={page === 1}
              >
                Précédent
              </button>

              {Array.from({ length: nbPages }, (_, i) => i + 1).map(n => (
                <button
                  key={n}
                  className={n === page ? "page-actif" : ""}
                  onClick={() => setPage(n)}
                >
                  {n}
                </button>
              ))}

              <button
                onClick={() => setPage(p => p + 1)}
                disabled={page === nbPages}
              >
                Suivant
              </button>
            </div>
          )}
        </>
      )}
    </div>
  )
}

export default VueConseiller