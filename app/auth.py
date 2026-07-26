# os per leggere le variabili d'ambiente
import os
# datetime, timedelta e timezone per calcolare la scadenza del token
from datetime import datetime, timedelta, timezone
# jwt per creare e firmare il token
from jose import JWTError, jwt
# CryptContext gestisce l'hashing e la verifica delle password in modo sicuro
from passlib.context import CryptContext
# load_dotenv legge il file .env e carica le variabili in os.environ
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
# OAuth2PasswordBearer è una classe di FastAPI che sa come estrarre il token
# dall'header "Authorization: Bearer <token>" di una richiesta
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app import models

# HTTPBearer fa apparire in Swagger un semplice campo dove incollare il token,
# senza aspettarsi username/password. Serve solo per swagger
oauth2_scheme = HTTPBearer()

# Carica le variabili definite in .env, rendendole accessibili con os.getenv
load_dotenv()

# Configuriamo il contesto per usare l'algoritmo bcrypt come schema di hashing
# "deprecated=auto" fa sì che passlib gestisca da solo eventuali algoritmi vecchi in futuro
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Funzione che prende una password in chiaro e restituisce il suo hash bcrypt
def hash_password(password: str) -> str:
    # Funzione che prende una password in chiaro e restituisce il suo hash bcrypt
    return pwd_context.hash(password)

# Funzione che verifica se una password in chiaro corrisponde a un hash salvato
def verify_password(plain_password: str, hashed_password: str) -> bool:
    # pwd_context.verify ricalcola l'hash della password in chiaro e lo confronta con quello salvato
    return pwd_context.verify(plain_password, hashed_password)

# Legge la chiave segreta dall'ambiente; se non la trova, usa un valore di default
# (il default va bene solo per sviluppo, mai in produzione)
SECRET_KEY = os.getenv("SECRET_KEY", "6a18fd0c1d36f646d952669bd05124a82cfdda70c8f0b1819f8ce9753afbd234")
# Legge l'algoritmo di firma dall'ambiente, default HS256 se non specificato
ALGORITHM = os.getenv("ALGORITHM", "HS256")
# Legge la durata di validità del token in minuti, converte in intero
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

# Funzione che crea un JWT a partire da un dizionario di dati (claim) da includere nel token
def create_access_token(data:dict) -> str:
    # Copiamo il dizionario per non modificare l'originale passato dal chiamante
    to_encode = data.copy()
    # datetime.now(timezone.utc) restituisce un datetime "aware", cioè che sa esplicitamente
    # di essere in UTC, invece di un datetime "naive" come faceva utcnow()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    # Aggiungiamo il claim standard "exp" (expiration), richiesto dallo standard JWT
    to_encode.update({"exp": expire})
    # Codifica e firma il token con la chiave segreta e l'algoritmo scelto
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    # Restituisce il token come stringa, pronto per essere inviato al client
    return encoded_jwt

# Funzione dependency: riceve automaticamente il token (grazie a oauth2_scheme)
# e una sessione DB (grazie a get_db), e restituisce l'utente autenticato
def get_current_user(
        # credentials contiene il token dentro il campo .credentials
        credentials: HTTPAuthorizationCredentials = Depends(oauth2_scheme),
        db: Session = Depends(get_db)
        ):
    # Prepariamo in anticipo l'eccezione da sollevare in caso di token non valido,
    # così evitiamo di ripetere lo stesso codice in più punti della funzione
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not valid or expired token",
        # Questo header è richiesto dallo standard OAuth2 per risposte 401
        headers={"WWW-Authenticate": "Bearer"}
    )
    try:
        # Estraiamo la stringa del token dall'oggetto credentials
        token = credentials.credentials
        # Decodifica il token verificando firma e scadenza con la stessa chiave/algoritmo
        # usati per crearlo; solleva JWTError se firma non valida, scaduto, o malformato
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        # Estrae il claim "sub" (subject), dove avevamo salvato l'id utente come stringa
        user_id: str = payload.get("sub")
        # Se il claim manca per qualche motivo, il token è considerato non valido
        if user_id is None:
            raise credentials_exception
    except JWTError:
        # Qualsiasi errore di decodifica/verifica finisce qui: trattiamo tutto come token non valido
        raise credentials_exception

    # Cerchiamo nel database l'utente corrispondente all'id estratto dal token
    # (convertiamo user_id in int perché nel DB la colonna id è un intero)
    user = db.query(models.User).filter(models.User.id == int(user_id)).first()
    # Se l'utente non esiste più (es. account eliminato dopo l'emissione del token),
    # il token non è più valido
    if user is None:
        raise credentials_exception

    # Se tutto è andato a buon fine, restituiamo l'oggetto utente:
    # questo sarà il valore che riceve ogni endpoint che usa questa dependency
    return user