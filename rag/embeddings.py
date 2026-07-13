from rag.vectorstore import initialiser_vectorstore

def initialiser_rag():
    """
    Initialiser la base vectorielle ChromaDB avec les produits AWB.
    A appeler une seule fois au démarrage de l'application.
    """
    try:
        collection = initialiser_vectorstore()
        print(f"RAG initialisé - {collection.count()} produits chargés")
        return collection
    except Exception as e:
        print(f"Erreur initialisation RAG : {e}")
        return None