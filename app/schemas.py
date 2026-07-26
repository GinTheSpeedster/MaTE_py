# FastAPI usa Pydantic per validare i dati in ingresso/uscita. La cosa importante da capire:
# gli schemi Pydantic (cosa arriva/esce dalle API) sono separati dai modelli SQLAlchemy
# (cosa sta nel database). Sono due livelli diversi, anche se descrivono "più o meno" la stessa entità.

# Perché separarli? Perché non vuoi mai restituire hashed_password in una risposta API,
# anche se è una colonna della tabella users. Con Pydantic controlli esattamente cosa entra e cosa esce.

# BaseModel è la classe base di Pydantic: ogni schema che definiamo eredita da questa
# EmailStr è un tipo speciale che valida automaticamente il formato di un indirizzo email
from pydantic import BaseModel, EmailStr

# Schema per i dati in INGRESSO quando un utente si registra
# (quello che il client invia nel body della richiesta POST /register)
class UserCreate(BaseModel):
    # Campo email: Pydantic valida che sia un formato email valido (es. "a@b.com")
    email: EmailStr
    # Campo password: stringa semplice, qui non ancora hashata (lo facciamo noi dopo)
    password: str

# Schema per i dati in USCITA quando restituiamo un utente
# (quello che il client riceve come risposta, es. dopo la registrazione)
class UserOut(BaseModel):
    # Includiamo l'id, utile al client per riferirsi a quell'utente in futuro
    id: int
    # Includiamo l'email, ma NON la password (nemmeno hashata): non deve mai uscire dall'API
    email: EmailStr
    # Includiamo lo stato dell'account
    is_active: bool

    # Configurazione speciale: dice a Pydantic che questo schema può essere costruito
    # anche a partire da un oggetto ORM (es. un'istanza di models.User),
    # leggendo gli attributi dell'oggetto invece di richiedere per forza un dizionario
    # In questo modo non serve passare un dizionario per costruire l'oggetto (ad esempio
    # UserOut(id=1, email="a@b.com", is_active=True)) ma basterebbe fare UserOut.model_validate(user_obj)
    # ed è pydantic a occuparsi di fare il mapping tra i campi corrispondenti che trova (ignorerebbe
    # quindi hashed_password che non è presente)
    class Config:
        from_attributes = True

# Schema per i dati in INGRESSO al login (stesse info della registrazione: email + password)
class UserLogin(BaseModel):
    email: EmailStr
    password: str

# Schema per la risposta del login: il token da usare nelle richieste successive
class Token(BaseModel):
    # Il token JWT vero e proprio, come stringa
    access_token: str
    # Il tipo di token: per JWT standard è sempre "bearer"
    token_type: str = "bearer"
