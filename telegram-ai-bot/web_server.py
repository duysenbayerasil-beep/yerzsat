import json
import requests
from fastapi import Request
from fastapi.responses import HTMLResponse
from calendar_integration import save_user_credentials

async def handle_oauth_callback_fastapi(request: Request):
    """FastAPI үшін Google OAuth2 кері байланысын (Callback) өңдеу"""
    # Google-дан келген уақытша код пен Telegram User ID-ні аламыз
    code = request.query_params.get('code')
    user_id = request.query_params.get('state') # Буфердегі state = Telegram ID
    
    if not code or not user_id:
        return HTMLResponse(
            content="<h3>❌ Қате: Авторизация коды немесе Пайдаланушы ID табылмады.</h3>", 
            status_code=400
        )
    
    try:
        # 1. credentials.json файлынан Google Client деректерін оқимыз
        with open('credentials.json', 'r') as f:
            config = json.load(f)['web']
            
        token_url = "https://oauth2.googleapis.com/token"
        
        # 2. Google API-ге уақытша кодты тұрақты Токенге айырбастау үшін POST сұраныс жібереміз
        data = {
            'code': code,
            'client_id': config['client_id'],
            'client_secret': config['client_secret'],
            'redirect_uri': 'http://localhost:8080/oauth2callback',
            'grant_type': 'authorization_code'
        }
        
        response = requests.post(token_url, data=data)
        token_data = response.json()
        
        if 'error' in token_data:
            error_msg = token_data.get('error_description', 'Белгісіз қате')
            return HTMLResponse(
                content=f"<h3>❌ Google-дан қате жауап келді: {error_msg}</h3>", 
                status_code=400
            )
            
        # 3. Келген токендерді Google Credentials объектісіне сәйкестендіріп жинаймыз
        from google.oauth2.credentials import Credentials
        credentials = Credentials(
            token=token_data.get('access_token'),
            refresh_token=token_data.get('refresh_token'),
            token_uri=token_url,
            client_id=config['client_id'],
            client_secret=config['client_secret'],
            scopes=['https://www.googleapis.com/auth/calendar']
        )
        
        # 4. Токенді Fernet арқылы шифрлап, файлға жазамыз
        save_user_credentials(int(user_id), credentials)
        
        # Браузерге әдемі жасыл жауап қайтарамыз
        success_html = """
        <html>
            <head><meta charset="utf-8"></head>
            <body style="font-family: Arial, sans-serif; text-align: center; margin-top: 50px;">
                <h2 style="color: #2ecc71;">🎉 Авторизация сәтті өтті!</h2>
                <p style="color: #34495e; font-size: 16px;">Енді бұл терезені жауып, Telegram ботқа қайта берсеңіз болады.</p>
            </body>
        </html>
        """
        return HTMLResponse(content=success_html, status_code=200)
        
    except Exception as e:
        return HTMLResponse(content=f"<h3>❌ Токен алу кезінде қате кетті: {e}</h3>", status_code=500)