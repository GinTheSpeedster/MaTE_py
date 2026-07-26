# Importiamo SessionLocal, la "fabbrica" di sessioni definita in database.py
from app.database import SessionLocal

# Funzione generatore che fornisce una sessione DB a ogni richiesta e la chiude alla fine
def get_db():
    # Crea una nuova sessione dal factory
    db = SessionLocal()
    try:
        # yield restituisce la sessione a chi la richiede (FastAPI, tramite Depends),
        # e mette in pausa questa funzione finché la richiesta non è terminata
        yield db
    finally:
        # Quando la richiesta è conclusa (anche in caso di errore), la sessione viene chiusa
        # per liberare la connessione al database
        db.close()