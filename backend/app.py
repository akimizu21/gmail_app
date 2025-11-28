from flask import Flask, request, jsonify, session, redirect
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from flask_cors import CORS
from dotenv import load_dotenv
import os

from creds import get_authorization_url, fetch_token, has_valid_token, get_user_token_path
from gmail_service import get_emails

# ✅ スコープ変更を許可する環境変数（最初に設定）
os.environ['OAUTHLIB_RELAX_TOKEN_SCOPE'] = '1'
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

from creds import get_authorization_url, fetch_token, has_valid_token, get_user_token_path
from gmail_service import get_emails

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "your-secret-key-here")

CORS(app, 
    resources={r"/api/*": {"origins": ["http://localhost:3000", "http://localhost:5173"]}},
    supports_credentials=True
)

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")

# ============================
# 認証関連API
# ============================

@app.route('/api/auth/google', methods=['POST'])
def google_auth():
    """Googleログイン"""
    try:
        data = request.get_json()
        token = data.get("token")

        idinfo = id_token.verify_oauth2_token(
            token, 
            google_requests.Request(), 
            GOOGLE_CLIENT_ID,
            clock_skew_in_seconds=10
        )

        user_info = {
            "google_sub": idinfo["sub"],
            "email": idinfo["email"],
            "name": idinfo.get("name", "")
        }

        session['google_id'] = user_info["google_sub"]
        session['email'] = user_info["email"]
        session['name'] = user_info["name"]

        # Gmail認証済みかチェック
        gmail_authorized = has_valid_token(user_info["google_sub"])

        return jsonify({
            "message": "認証成功", 
            "user": user_info,
            "gmail_authorized": gmail_authorized
        }), 200

    except ValueError as e:
        print(f"ValueError: {str(e)}")
        return jsonify({"error": f"Invalid token: {str(e)}"}), 400
    except Exception as e:
        print(f"Exception: {str(e)}")
        return jsonify({"error": f"認証エラー: {str(e)}"}), 500

@app.route('/api/auth/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({"message": "ログアウトしました"}), 200

@app.route('/api/user', methods=['GET'])
def get_user():
    if 'google_id' not in session:
        return jsonify({"error": "未ログイン"}), 401
    
    gmail_authorized = has_valid_token(session['google_id'])
    
    return jsonify({
        "google_id": session['google_id'],
        "email": session['email'],
        "name": session['name'],
        "gmail_authorized": gmail_authorized
    }), 200

# ============================
# Gmail認証フロー
# ============================

@app.route('/api/gmail/authorize', methods=['GET'])
def gmail_authorize():
    """Gmail認証を開始"""
    if 'google_id' not in session:
        return jsonify({"error": "先にログインしてください"}), 401
    
    authorization_url, state = get_authorization_url()
    session['oauth_state'] = state
    
    return jsonify({"authorization_url": authorization_url}), 200

@app.route('/api/gmail/callback')
def gmail_callback():
    """Gmail認証のコールバック"""
    try:
        if 'google_id' not in session:
            return redirect('http://localhost:5173/?error=not_logged_in')
        
        user_id = session['google_id']
        fetch_token(request.url, user_id)
        
        print(f"✅ Gmail認証成功: {get_user_token_path(user_id)}")
        return redirect('http://localhost:5173/dashboard?gmail_auth=success')
    
    except Exception as e:
        print(f"Gmail認証エラー: {str(e)}")
        return redirect('http://localhost:5173/dashboard?gmail_auth=error')

# ============================
# Gmail API
# ============================

@app.route('/api/gmail', methods=['GET'])
def get_gmail_data():
    """ログインユーザーのGmailを取得"""
    if 'google_id' not in session:
        return jsonify({"error": "ログインしてください"}), 401
    
    user_id = session['google_id']
    
    if not has_valid_token(user_id):
        return jsonify({
            "error": "Gmail認証が必要です",
            "needs_auth": True
        }), 401
    
    try:
        emails = get_emails(user_id, max_results=10)
        return jsonify({"emails": emails}), 200
    
    except Exception as e:
        print(f"Gmail取得エラー: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Gmail取得エラー: {str(e)}"}), 500

if __name__ == '__main__':
    print("=" * 50)
    print("✅ Flaskアプリを起動しました")
    print("=" * 50)
    app.run(debug=True, port=5000)