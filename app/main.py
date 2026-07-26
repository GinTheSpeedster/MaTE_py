# Importa la classe FastAPI, il cuore del framework: un'istanza di questa classe è la nostra applicazione
# Importiamo Depends: meccanismo di FastAPI per "iniettare" dipendenze (es. sessione DB) in un endpoint
# HTTPException: per restituire errori HTTP con codice e messaggio personalizzati
from fastapi import FastAPI, Depends, HTTPException
# Importa Base (classe genitore dei modelli ORM) ed engine (la connessione al database)
from app.database import Base, engine
# Importa il modulo models: anche se non usiamo direttamente "models" nel codice,
# questo import è necessario perché fa sì che Python "esegua" quel file,
# registrando la classe User (e le altre che aggiungeremo) dentro Base.metadata
from app import models
# Session: il tipo della sessione SQLAlchemy, usato per l'annotazione di tipo
from sqlalchemy.orm import Session
# Importiamo gli schemi Pydantic che abbiamo definito
from app import schemas
# Importiamo la funzione get_db, la dependency per ottenere una sessione DB
from app.dependencies import get_db
# Importiamo la funzione per hashare la password
from app.auth import hash_password, verify_password, create_access_token, get_current_user

# Crea un'istanza dell'applicazione FastAPI: questo oggetto "app" è quello
# che uvicorn userà per far partire il server
app = FastAPI()

# Chiede a SQLAlchemy di creare fisicamente le tabelle nel database,
# basandosi su tutti i modelli registrati in Base.metadata (per ora solo User)
# Se le tabelle esistono già, questa istruzione non fa nulla (non le sovrascrive)
Base.metadata.create_all(bind=engine)

# @app.get("/") è un decoratore: dice a FastAPI "quando arriva una richiesta HTTP GET
# sulla rotta / (la radice), esegui la funzione qui sotto"
@app.get("/")
def read_root():
    return {"status": "ok"}

# response_model=schemas.UserOut dice a FastAPI: "qualsiasi cosa restituisca questa funzione,
# filtrala e formattala secondo lo schema UserOut" (quindi niente password nella risposta)
@app.post("/register", response_model=schemas.UserOut)
# user: schemas.UserCreate dice a FastAPI di leggere il body JSON della richiesta
# e validarlo secondo lo schema UserCreate (email + password)
# db: Session = Depends(get_db) inietta una sessione DB fresca per questa richiesta
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    # Controlliamo se esiste già un utente con questa email nel database
    existing_user = db.query(models.User).filter(models.User.email == user.email).first()
    # Se esiste già, restituiamo un errore 400 (Bad Request) con un messaggio chiaro
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already present")

    # Creiamo una nuova istanza del modello ORM User, con la password HASHATA (mai in chiaro)
    new_user = models.User(
        email=user.email,
        hashed_password=hash_password(user.password)
    )
    # Aggiungiamo il nuovo oggetto alla sessione (per ora solo "in memoria" lato Python)
    db.add(new_user)
    # Confermiamo la modifica nel database (scrive davvero la riga nella tabella)
    db.commit()
    # Ricarica l'oggetto dal database, popolando anche i campi generati dal DB stesso (es. id)
    db.refresh(new_user)
    # Restituiamo l'oggetto ORM: FastAPI lo converte automaticamente in UserOut grazie a response_model
    return new_user

# response_model=schemas.Token dice a FastAPI di formattare la risposta secondo questo schema
@app.post("/login", response_model=schemas.Token)
def login(credentials: schemas.UserLogin, db: Session = Depends(get_db)):
    # Cerchiamo nel database un utente con l'email fornita
    user = db.query(models.User).filter(models.User.email == credentials.email).first()

    # Se l'utente non esiste, OPPURE la password non corrisponde all'hash salvato,
    # restituiamo lo STESSO errore generico in entrambi i casi
    if not user or not verify_password(credentials.password, user.hashed_password):
        # Errore 401 (Unauthorized): non specifichiamo se è l'email o la password sbagliata,
        # per non dare indizi utili a chi tenta un attacco (email enumeration)
        raise HTTPException(status_code=401, detail="Not valid credentials")

    # Creiamo il token JWT, includendo come claim "sub" (subject) l'id dell'utente,
    # convertito in stringa (per convenzione JWT, "sub" deve essere una stringa)
    access_token = create_access_token(data={"sub": str(user.id)})

    # Restituiamo il token; token_type viene impostato di default a "bearer" dallo schema
    return {"access_token": access_token}

# Endpoint di esempio protetto: richiede un token valido per essere chiamato
@app.get("/me", response_model=schemas.UserOut)
# current_user viene popolato automaticamente da get_current_user:
# se il token non è valido, la richiesta si blocca PRIMA di entrare in questa funzione,
# con una risposta 401 automatica
def read_current_user(current_user: models.User = Depends(get_current_user)):
    # Restituiamo semplicemente l'utente estratto dal token, filtrato da response_model
    return current_user

# Endpoint di esempio protetto: richiede un token valido per essere chiamato ma non usa l'utente restituito,
# quindi si può usare l'agormento dependencies del decoratore per definire il metodo di verifica dell'accesso
@app.get("/protetto", dependencies=[Depends(get_current_user)])
# Nota: qui NON c'è nessun parametro "current_user" o "_" nella firma della funzione
def endpoint_protetto():
    return {"messaggio": "Questo endpoint è protetto"}