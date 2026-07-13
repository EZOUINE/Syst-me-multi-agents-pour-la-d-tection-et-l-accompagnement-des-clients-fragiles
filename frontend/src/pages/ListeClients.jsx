function ListeClients({ clients, onAnalyser, loading }) {
  return (
    <div className="liste-clients">
      <h2>Clients</h2>
      <p className="sous-titre">
        Portefeuille suivi — lancez une analyse pour détecter les signaux de fragilité
      </p>

      {clients.length === 0 ? (
        <div className="aucun-rapport">
          Aucun client à afficher.
        </div>
      ) : (
        <table className="tableau">
          <thead>
            <tr>
              <th>Identifiant</th>
              <th>Nom</th>
              <th>Prénom</th>
              <th>Salaire mensuel</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {clients.map(client => (
              <tr key={client.client_id}>
                <td className="cellule-id">{client.client_id}</td>
                <td>{client.nom}</td>
                <td>{client.prenom}</td>
                <td className="cellule-montant">
                  {parseFloat(client.salaire).toLocaleString("fr-FR")} MAD
                </td>
                <td className="cellule-action">
                  <button
                    className="btn-analyser"
                    onClick={() => onAnalyser(client.client_id)}
                    disabled={loading}
                  >
                    {loading ? "Analyse en cours" : "Analyser"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}

export default ListeClients