from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# URL di connessione: "sqlite:///./app.db" dice a SQLAlchemy di usare SQLite
# con un file chiamato app.db nella cartella corrente (creato automaticamente se non esiste)
SQL_ALCHEMY_DATABASE_URL = "sqlite:///./app.db"

# Crea l'engine, cioè l'oggetto che gestisce davvero la connessione al database
engine = create_engine(
    SQL_ALCHEMY_DATABASE_URL,
    # Opzione necessaria solo per SQLite: di default permette l'uso da un solo thread,
    # bisogna disattivarla perché FastAPI può gestire richieste su thread diversi
    connect_args={"check_same_thread": False}
)

# sessionmaker crea una "fabbrica" di sessioni: ogni sessione è una conversazione col DB
# (query, insert, update...) che poi si chiude quando abbiamo finito
SessionLocal = sessionmaker(
    # non salva automaticamente ogni operazione: decide il programmatore quando fare commit
    autocommit=False,
    # non invia automaticamente le modifiche pendenti prima di ogni query
    autoflush=False,
    # collega la sessione all'engine creato sopra
    bind=engine)

# Base è la classe da cui erediteranno tutti i nostri modelli (es. User)
# SQLAlchemy la usa per sapere quali classi Python corrispondono a quali tabelle
# La sua creazione è delegata alla funzione factory declarative_base()
# Tutte le classi entità che erediteranno da Base useranno un hook che attiva la registrazione automatica della classe come tabella
Base = declarative_base()