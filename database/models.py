from sqlalchemy import Column, Integer, String, Numeric, Boolean, Text, TIMESTAMP, ForeignKey
from sqlalchemy.sql import func
from database.db import Base

class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True)
    client_id = Column(String(20), unique=True, nullable=False)
    nom = Column(String(100), nullable=False)
    prenom = Column(String(100), nullable=False)
    salaire = Column(Numeric(10, 2))
    email = Column(String(120))
    solde = Column(Numeric(10, 2))
    montant_credits = Column(Numeric(10, 2))
    compte_epargne = Column(Boolean)
    date_creation = Column(TIMESTAMP, server_default=func.now())
    

class Compte(Base):
    __tablename__ = "comptes"

    id = Column(Integer, primary_key=True)
    client_id = Column(String(20), ForeignKey("clients.client_id"))
    banque = Column(String(50))              # AWB, BCP, CIH, BMCE, SG
    type_compte = Column(String(30))         # courant, epargne
    numero_compte = Column(String(30))
    solde_actuel = Column(Numeric(12, 2))
    date_creation = Column(TIMESTAMP, server_default=func.now())


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True)
    compte_id = Column(Integer, ForeignKey("comptes.id"))
    date_operation = Column(TIMESTAMP)
    date_valeur = Column(TIMESTAMP)
    libelle = Column(String(200))
    categorie = Column(String(50))           # salaire, loyer, credit, facture, retrait, virement...
    debit = Column(Numeric(12, 2), default=0)
    credit = Column(Numeric(12, 2), default=0)
    solde_apres = Column(Numeric(12, 2))

class CreditInfo(Base):
    __tablename__ = "creditinfo"

    id = Column(Integer, primary_key=True)
    client_id = Column(String(20), ForeignKey("clients.client_id"))
    etablissement = Column(String(50))        # BCP, CIH, Wafasalaf, Salafin, AWB...
    type_credit = Column(String(30))          # immobilier, conso, auto, revolving
    montant_initial = Column(Numeric(12, 2))
    capital_restant_du = Column(Numeric(12, 2))
    mensualite = Column(Numeric(10, 2))
    date_debut = Column(TIMESTAMP)
    statut = Column(String(20))               # en_cours, solde, impaye, contentieux
    nb_impayes = Column(Integer, default=0)

class Analyse(Base):
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True)
    client_id = Column(String(20), ForeignKey("clients.client_id"))
    score_fragilite = Column(Integer)
    niveau_risque = Column(String(20))
    triggers_detectes = Column(Text)
    date_analyse = Column(TIMESTAMP, server_default=func.now())


class Rapport(Base):
    __tablename__ = "rapports"

    id = Column(Integer, primary_key=True)
    client_id = Column(String(20), ForeignKey("clients.client_id"))
    rapport = Column(Text)
    mail = Column(Text)
    statut = Column(String(50), default="en_attente_validation")
    conseiller = Column(String(100))
    decision = Column(String(20))
    motif_refus = Column(Text)
    date_creation = Column(TIMESTAMP, server_default=func.now())
    date_validation = Column(TIMESTAMP)

class JournalAudit(Base):
    __tablename__ = "journal_audit"

    id = Column(Integer, primary_key=True)
    horodatage = Column(TIMESTAMP, server_default=func.now())
    utilisateur = Column(String(100))
    action = Column(String(50))
    client_id = Column(String(20))
    details = Column(Text)