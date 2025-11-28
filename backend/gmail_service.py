from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
import base64
import os

SCOPES = ['https://mail.google.com/']

def get_header(headers, name):
    """ヘッダーから指定した名前の値を取得"""
    for h in headers:
        if h['name'].lower() == name:
            return h['value']
    return None

def base64_decode(data):
    """Base64デコード"""
    return base64.urlsafe_b64decode(data).decode()

def get_body(body):
    """本文を取得"""
    if body['size'] > 0 and 'data' in body:
        return base64_decode(body['data'])
    return None

def get_parts_body(body):
    """パーツから本文を取得"""
    if (body['size'] > 0
        and 'data' in body.keys()
        and 'mimeType' in body.keys()
        and body['mimeType'] == 'text/plain'):
        return base64_decode(body['data'])
    return None

def get_parts(parts):
    """パーツを再帰的に処理して本文を取得"""
    for part in parts:
        if part['mimeType'] == 'text/plain':
            if 'data' in part['body']:
                b = base64_decode(part['body']['data'])
                if b is not None:
                    return b

        if 'body' in part.keys():
            b = get_parts_body(part['body'])
            if b is not None:
                return b

        if 'parts' in part.keys():
            b = get_parts(part['parts'])
            if b is not None:
                return b
    return None

def get_email_body(payload):
    """メール本文を取得（統合関数）"""
    body_data = None
    parts_data = None
    
    body = payload.get('body', {})
    body_data = get_body(body) if body.get('size', 0) > 0 else None
    
    if 'parts' in payload:
        parts_data = get_parts(payload['parts'])
    
    return body_data if body_data is not None else parts_data

def get_user_token_path(user_id):
    """ユーザーごとのtoken.jsonパスを返す"""
    return f'tokens/{user_id}.json'

def get_credentials(user_id):
    """ユーザーの認証情報を取得（必要なら更新）"""
    token_path = get_user_token_path(user_id)
    
    if not os.path.exists(token_path):
        return None
    
    creds = Credentials.from_authorized_user_file(token_path, SCOPES)
    
    # トークンが期限切れなら更新
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(token_path, 'w') as token:
            token.write(creds.to_json())
    
    return creds

def get_emails(user_id, max_results=10):
    """指定ユーザーのGmailからメールを取得してリストで返す"""
    creds = get_credentials(user_id)
    
    if not creds:
        raise Exception("Gmail認証が必要です")
    
    service = build('gmail', 'v1', credentials=creds)

    messages = service.users().messages().list(
        userId='me',
        maxResults=max_results
    ).execute().get('messages', [])

    email_list = []

    for message in messages:
        m_data = service.users().messages().get(
            userId='me',
            id=message['id']
        ).execute()

        headers = m_data['payload']['headers']
        body = get_email_body(m_data['payload'])

        email_list.append({
            'id': message['id'],
            'date': get_header(headers, 'date'),
            'from': get_header(headers, 'from'),
            'to': get_header(headers, 'to'),
            'subject': get_header(headers, 'subject'),
            'snippet': m_data.get('snippet', ''),
            'body': body[:1000] if body else ''
        })

    return email_list