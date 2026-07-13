import chromadb
import json
import os
from langchain_openai import OpenAIEmbeddings
from config import OPENAI_API_KEY, EMBEDDING_MODEL

def initialiser_vectorstore():
    client = chromadb.PersistentClient(path="./rag/chroma_db")
    try:
       collection = client.get_or_create_collection(name="produits_awb")
       if collection.count() > 0:
           print(f"RAG déjà initialisé - {collection.count()} produits en cache")
           return collection
    except:
        pass
    collection = client.get_or_create_collection(name="produits_awb")

    chemin = os.path.join(os.path.dirname(__file__),'products.json')
    with open(chemin, 'r', encoding='utf-8') as f :
        products = json.load(f)

    documents = []
    ids = []
    metadatas = []

    for trigger, produits in products.items():
        for produit in produits:
            documents.append(produit["description"])
            ids.append(produit["id"]+ "_" + trigger)
            metadatas.append({
                "trigger":trigger,
                "nom": produit["nom"],
                "id": produit["id"]
            })
    collection.add(documents=documents, ids=ids, metadatas=metadatas)
    return collection

def rechercher_produits(triggers : list, n_resultats: int =3) -> list:
    """
    Recherche les produits AWB les plus adaptés aux triggers détectés
    """
    collection = initialiser_vectorstore()
    query = " ".join(triggers)

    resultats= collection.query(
        query_texts=[query],
        n_results=n_resultats
    )

    produits = []
    for i, metadata in enumerate(resultats["metadatas"][0]):
        produits.append({
            "nom": metadata["nom"],
            "trigger": metadata["trigger"],
            "description": resultats["documents"][0][i]
        })
    return produits