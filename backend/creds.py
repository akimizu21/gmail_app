from google_auth_oauthlib.flow import Flow
import os

SCOPES = ['https://mail.google.com/']

def get_flow(redirect_uri='http://localhost:5000/api/gmail/callback'):
    """OAuth Flowを作成"""
    flow = Flow.from_client_secrets_file(
        'client_secret.json',
        scopes=SCOPES,
        redirect_uri=redirect_uri
    )
    # ✅ スコープの変更を許可
    flow.oauth2session._client.default_token_placement = 'query'
    return flow

def get_authorization_url():
    """認証URLを取得"""
    flow = get_flow()
    authorization_url, state = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true',
        prompt='consent'
    )
    return authorization_url, state

def fetch_token(authorization_response, user_id):
    """認証コードからトークンを取得して保存"""
    flow = get_flow()
    
    # ✅ スコープの変更を無視する設定
    os.environ['OAUTHLIB_RELAX_TOKEN_SCOPE'] = '1'
    
    flow.fetch_token(authorization_response=authorization_response)
    credentials = flow.credentials
    
    # ユーザーごとにトークンを保存
    token_path = get_user_token_path(user_id)
    os.makedirs('tokens', exist_ok=True)
    with open(token_path, 'w') as token:
        token.write(credentials.to_json())
    
    print(f"✅ トークン保存完了: {token_path}")
    return credentials

def get_user_token_path(user_id):
    """ユーザーごとのtoken.jsonパスを返す"""
    return f'tokens/{user_id}.json'

def has_valid_token(user_id):
    """ユーザーのトークンが存在するか確認"""
    token_path = get_user_token_path(user_id)
    return os.path.exists(token_path)