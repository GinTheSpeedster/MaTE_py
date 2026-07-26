# Column: definisce una colonna di una tabella
# Integer, String, Boolean: tipi di dato delle colonne
from sqlalchemy import Column, Integer, String, Boolean
# Importiamo Base dal file database.py: serve come classe genitore per il modello
from app.database import Base

# Ogni classe che eredita da Base rappresenta una tabella nel database
class User(Base):
    # Nome della tabella creata nel database
    # Definizione standard intercettata dalla metaclasse Base che indica come questo sia il nome della tabella
    __tablename__ = "users"

    # Colonna id: intero, chiave primaria (identifica univocamente ogni riga)
    # index=True crea un indice per velocizzare le ricerche per id
    id = Column(Integer, primary_key=True, index=True)

    # Colonna email: stringa, unique=True impedisce due utenti con la stessa email,
    # index=True velocizza le ricerche per email, nullable=False la rende obbligatoria
    email = Column(String, unique=True, index=True, nullable=False)

    # Colonna hashed_password: stringa obbligatoria che conterrà SOLO l'hash della password,
    # mai la password in chiaro
    hashed_password = Column(String, nullable=False)

    # Colonna is_active: booleano che indica se l'account è attivo,
    # default=True significa che ogni nuovo utente parte come attivo
    is_active = Column(Boolean, default=True)