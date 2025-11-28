import { BrowserRouter as Router, Routes, Route, useNavigate, useSearchParams } from "react-router-dom";
import { GoogleLogin } from "@react-oauth/google";
import axios from "axios";
import { useState, useEffect } from "react";

function LoginPage() {
  const navigate = useNavigate();

  const handleLoginSuccess = async (credentialResponse) => {
    try {
      const token = credentialResponse.credential;
      const res = await axios.post(
        "http://localhost:5000/api/auth/google",
        { token },
        { withCredentials: true }
      );

      console.log("ログイン成功:", res.data);
      navigate("/dashboard");
    } catch (err) {
      console.error("認証エラー:", err);
      alert("ログインに失敗しました。");
    }
  };

  return (
    <div style={{ padding: "2rem", textAlign: "center" }}>
      <h1>就活スケジュール管理</h1>
      <p style={{ marginBottom: "2rem", color: "#666" }}>
        Googleアカウントでログインしてください
      </p>
      <GoogleLogin
        onSuccess={handleLoginSuccess}
        onError={() => console.log("Login Failed")}
      />
    </div>
  );
}

function Dashboard() {
  const [emails, setEmails] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [user, setUser] = useState(null);
  const [needsGmailAuth, setNeedsGmailAuth] = useState(false);
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const fetchUser = async () => {
    try {
      const res = await axios.get(
        "http://localhost:5000/api/user",
        { withCredentials: true }
      );
      setUser(res.data);
      setNeedsGmailAuth(!res.data.gmail_authorized);
    } catch (err) {
      if (err.response?.status === 401) {
        navigate("/");
      }
    }
  };

  const fetchEmails = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await axios.get(
        "http://localhost:5000/api/gmail",
        { withCredentials: true }
      );
      setEmails(res.data.emails || []);
      setNeedsGmailAuth(false);
    } catch (err) {
      if (err.response?.data?.needs_auth) {
        setNeedsGmailAuth(true);
      } else {
        setError(err.response?.data?.error || "メール取得エラー");
      }
    } finally {
      setLoading(false);
    }
  };

  const handleGmailAuth = async () => {
    try {
      const res = await axios.get(
        "http://localhost:5000/api/gmail/authorize",
        { withCredentials: true }
      );
      window.location.href = res.data.authorization_url;
    } catch (err) {
      alert("Gmail認証の開始に失敗しました");
    }
  };

  const handleLogout = async () => {
    await axios.post(
      "http://localhost:5000/api/auth/logout",
      {},
      { withCredentials: true }
    );
    navigate("/");
  };

  useEffect(() => {
    const gmailAuth = searchParams.get('gmail_auth');
    if (gmailAuth === 'success') {
      window.history.replaceState({}, '', '/dashboard');
    }
    
    fetchUser();
    fetchEmails();
  }, []);

  return (
    <div style={{ padding: "2rem", maxWidth: "800px", margin: "0 auto" }}>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "2rem" }}>
        <h2>ダッシュボード</h2>
        <div>
          {user && <span style={{ marginRight: "1rem" }}>👤 {user.name}</span>}
          <button onClick={handleLogout} style={{ padding: "0.5rem 1rem" }}>
            ログアウト
          </button>
        </div>
      </div>

      {needsGmailAuth ? (
        <div style={{ textAlign: "center", padding: "2rem", backgroundColor: "#fff3cd", borderRadius: "8px" }}>
          <h3>Gmail認証が必要です</h3>
          <p>メールを取得するには、Gmailへのアクセスを許可してください</p>
          <button 
            onClick={handleGmailAuth}
            style={{ 
              padding: "1rem 2rem", 
              fontSize: "16px",
              backgroundColor: "#4285f4",
              color: "white",
              border: "none",
              borderRadius: "4px",
              cursor: "pointer"
            }}
          >
            Gmailを認証する
          </button>
        </div>
      ) : (
        <div>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <h3>📧 最新のメール</h3>
            <button onClick={fetchEmails} disabled={loading}>
              {loading ? "読み込み中..." : "再読み込み"}
            </button>
          </div>
          
          {error && <p style={{ color: "red" }}>{error}</p>}
          
          {emails.map((email) => (
            <div key={email.id} style={{ border: "1px solid #ddd", padding: "1rem", margin: "0.5rem 0", borderRadius: "8px" }}>
              <h4>{email.subject || "（件名なし）"}</h4>
              <p style={{ fontSize: "0.85rem", color: "#666" }}>
                <strong>差出人:</strong> {email.from}
              </p>
              <p style={{ fontSize: "0.85rem", color: "#666" }}>
                <strong>日時:</strong> {email.date}
              </p>
              <p>{email.snippet}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<LoginPage />} />
        <Route path="/dashboard" element={<Dashboard />} />
      </Routes>
    </Router>
  );
}

export default App;