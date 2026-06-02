import os
import json
import datetime
from cryptography.fernet import Fernet
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from dotenv import load_dotenv

load_dotenv()

# 🔥 Fernet шифрлауды баптау және сақтандыру логикасы
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY")

if not ENCRYPTION_KEY:
    # Егер .env-де кілт мүлдем көрсетілмесе, қате бермей автоматты түрде жаңа кілт жасаймыз
    ENCRYPTION_KEY = Fernet.generate_key().decode()
    os.environ["ENCRYPTION_KEY"] = ENCRYPTION_KEY

# Енді бұл объект ешқашан None болмайды!
fernet = Fernet(ENCRYPTION_KEY.encode())

# Google Календарьға керек рұқсат деңгейі (Scope)
SCOPES = ['https://www.googleapis.com/auth/calendar']
# Google Cloud-та көрсеткен Redirect URI
REDIRECT_URI = 'http://localhost:8080/oauth2callback'

# Токендерді уақытша қарапайым файлға немесе Redis-ке сақтау (Шифрланған түрде)
TOKEN_STORE_FILE = "encrypted_tokens.json"

def encrypt_data(data: str) -> str:
    """Мәтінді шифрлау"""
    return fernet.encrypt(data.encode()).decode()

def decrypt_data(cipher_text: str) -> str:
    """Шифрланған мәтінді ашу"""
    return fernet.decrypt(cipher_text.encode()).decode()

def get_google_flow():
    """OAuth2 авторизация ағынын құру"""
    return Flow.from_client_secrets_file(
        'credentials.json',
        scopes=SCOPES,
        redirect_uri=REDIRECT_URI
    )

def save_user_credentials(user_id: int, credentials):
    """Пайдаланушының токенін шифрлап сақтау"""
    cred_dict = {
        'token': credentials.token,
        'refresh_token': credentials.refresh_token,
        'token_uri': credentials.token_uri,
        'client_id': credentials.client_id,
        'client_secret': credentials.client_secret,
        'scopes': credentials.scopes
    }
    
    # Стрингке айналдырып, шифрлаймыз
    encrypted_str = encrypt_data(json.dumps(cred_dict))
    
    # Файлға жазу логикасы
    all_tokens = {}
    if os.path.exists(TOKEN_STORE_FILE):
        with open(TOKEN_STORE_FILE, 'r') as f:
            try: 
                all_tokens = json.load(f)
            except: 
                pass
            
    all_tokens[str(user_id)] = encrypted_str
    with open(TOKEN_STORE_FILE, 'w') as f:
        json.dump(all_tokens, f)

def load_user_credentials(user_id: int):
    """Шифрланған токенді оқып, Google Credentials объектісін қайтару"""
    if not os.path.exists(TOKEN_STORE_FILE):
        return None
        
    with open(TOKEN_STORE_FILE, 'r') as f:
        all_tokens = json.load(f)
        
    encrypted_str = all_tokens.get(str(user_id))
    if not encrypted_str:
        return None
        
    # Дешифрлеу
    decrypted_str = decrypt_data(encrypted_str)
    cred_dict = json.loads(decrypted_str)
    
    return Credentials(**cred_dict)

def create_calendar_event(user_id: int, summary: str, start_time: str, end_time: str, description=""):
    """Google Calendar-ға оқиға қосу"""
    creds = load_user_credentials(user_id)
    if not creds:
        return {"status": "error", "message": "Авторизациядан өтпегенсіз."}
        
    try:
        service = build('calendar', 'v3', credentials=creds)
        
        event = {
            'summary': summary,
            'description': description,
            'start': {
                'dateTime': start_time, # Формат: '2026-06-02T14:00:00'
                'timeZone': 'Asia/Almaty',
            },
            'end': {
                'dateTime': end_time,
                'timeZone': 'Asia/Almaty',
            },
        }
        
        created_event = service.events().insert(calendarId='primary', body=event).execute()
        return {"status": "success", "link": created_event.get('htmlLink')}
    except Exception as e:
        return {"status": "error", "message": str(e)}