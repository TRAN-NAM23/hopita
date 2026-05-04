import { useEffect, useState } from 'react';
import ChatPage from './pages/ChatPage';
import UploadPage from './pages/UploadPage';
import AuthPage from './pages/AuthPage';
import Sidebar from './components/Sidebar';
import './index.css';

function App() {
  const [auth, setAuth] = useState(null);
  const [activePage, setActivePage] = useState('chat');
  const [initialQuestion, setInitialQuestion] = useState('');

  useEffect(() => {
    const saved = localStorage.getItem('ai_auth');
    if (saved) {
      setAuth(JSON.parse(saved));
    }
  }, []);

  const handleAuthSuccess = (authData) => {
    localStorage.setItem('ai_auth', JSON.stringify(authData));
    localStorage.setItem('ai_auth_token', authData.token);
    setAuth(authData);
  };

  const handleLogout = () => {
    localStorage.removeItem('ai_auth');
    localStorage.removeItem('ai_auth_token');
    setAuth(null);
  };

  if (!auth) {
    return <AuthPage onAuthSuccess={handleAuthSuccess} />;
  }

  return (
    <div className="app-shell with-sidebar">
      <Sidebar onSelectConversation={(id) => {
        // pass selected conversation id to ChatPage via localStorage
        localStorage.setItem('selected_conversation_id', id);
        setActivePage('chat');
      }} onNewConversation={() => {
        // start a new conversation: open chat and clear current history
        setInitialQuestion('');
        localStorage.setItem('start_new_conversation', '1');
        setActivePage('chat');
      }} />
      <div className="main-area">
        <header className="app-header">
        <div>
          <h1>AI Assistant</h1>
          <p className="app-tagline">Chat với AI và upload tài liệu nhanh chóng.</p>
          <p className="auth-summary">
            <strong>{auth.username}</strong> · role: <em>{auth.role}</em>
          </p>
        </div>
        <div className="page-controls">
          <nav className="page-nav">
            <button
              type="button"
              className={activePage === 'chat' ? 'active' : ''}
              onClick={() => setActivePage('chat')}
            >
              Chat
            </button>
            <button
              type="button"
              className={activePage === 'upload' ? 'active' : ''}
              onClick={() => setActivePage('upload')}
            >
              Upload
            </button>
          </nav>
          <button type="button" className="logout-button" onClick={handleLogout}>
            Logout
          </button>
        </div>
        </header>

        <main className="app-main">
          {activePage === 'chat' ? (
            <ChatPage user={auth} initialQuestion={initialQuestion} />
          ) : (
            <UploadPage user={auth} onUploadComplete={(filename) => {
              // prefills chat with a suggested instruction and open chat
              const text = `Dựa trên file ${filename}, vui lòng lọc dữ liệu theo yêu cầu của tôi:`;
              setInitialQuestion(text);
              // persist to localStorage so ChatPage can pick it up on mount
              localStorage.setItem('initial_chat_question', text);
              setActivePage('chat');
            }} />
          )}
        </main>
      </div>
    </div>
  );
}

export default App;
