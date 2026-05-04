import { useState, useEffect } from 'react';
import ChatBox from '../components/ChatBox';
import { sendChatMessage } from '../services/api';
import { fetchConversation } from '../services/api';

const defaultHistory = [
  { role: 'assistant', content: 'Xin chào! Tôi là AI Assistant. Hãy gửi câu hỏi của bạn.' },
];

// Map user role to department
const roleToDepartmentMap = {
  'Giám Đốc': 'ceo',
  'Nhân sự': 'hr',
  'Kinh Doanh': 'sales',
  'Kỹ Thuật': 'dev',
  'Marketing': 'marketing',
  'Tài Chính': 'finance',
};

function ChatPage({ user }) {
  // allow prefilled question when navigated from upload
  const [prefill, setPrefill] = useState('');
  const [history, setHistory] = useState(defaultHistory);
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  // on mount, read any initial question passed via localStorage or global
  useEffect(() => {
    const globalPrefill = window.__INITIAL_CHAT_QUESTION || '';
    const stored = localStorage.getItem('initial_chat_question') || '';
    const ps = stored || globalPrefill;
    if (ps) {
      setQuestion(ps);
      localStorage.removeItem('initial_chat_question');
      if (globalPrefill) window.__INITIAL_CHAT_QUESTION = '';
    }
    // also check for file attachment persisted by UploadPage
    try {
      const at = localStorage.getItem('initial_chat_attachment');
      if (at) {
        const attach = JSON.parse(at);
        // create a chat message showing the attachment
        const raw = attach.path ? attach.path : `/upload/download?filename=${encodeURIComponent(attach.filename)}`;
        const link = raw.startsWith('/') ? `${window.location.origin}${raw}` : raw;
        const md = `**Đã upload tệp:** [${attach.filename}](${link})`;
        setHistory((h) => [
          ...h,
          { role: 'user', content: md },
        ]);
        localStorage.removeItem('initial_chat_attachment');
      }
    } catch (e) {
      // ignore parse errors
    }
    // If start_new_conversation flag is set, clear history
    try {
      const sn = localStorage.getItem('start_new_conversation');
      if (sn) {
        setHistory(defaultHistory);
        setQuestion('');
        localStorage.removeItem('start_new_conversation');
      }
    } catch (e) {}
  }, []);

  // Get department from user role
  const department = roleToDepartmentMap[user.role] || 'general';

  // If App set selected conversation id in localStorage, load it
  useEffect(() => {
    const sel = localStorage.getItem('selected_conversation_id');
    if (sel) {
      fetchConversation(sel).then((doc) => {
        if (doc && doc.history) {
          setHistory(doc.history.map((m) => ({ role: m.role || m['role'], content: m.content || m['content'] })));
          setQuestion('');
        }
      }).catch(() => {});
      localStorage.removeItem('selected_conversation_id');
    }
  }, []);

  const handleSubmit = async () => {
    if (!question.trim()) {
      setError('Vui lòng nhập câu hỏi.');
      return;
    }

    setError('');
    setLoading(true);

    try {
      const response = await sendChatMessage(question, history, department);
      setHistory((prev) => [
        ...prev,
        { role: 'user', content: question },
        { role: 'assistant', content: response.answer },
      ]);
      setQuestion('');
    } catch (err) {
      setError('Không thể kết nối với backend. Vui lòng thử lại.');
    } finally {
      setLoading(false);
    }
  };

  

  return (
    <section className="page-section">
      <div className="page-meta">
        <h2>Chat với AI</h2>
        <p>Xin chào <strong>{user.username}</strong>, role của bạn là <strong>{user.role}</strong>.</p>
      </div>
      <ChatBox
        history={history}
        question={question}
        onQuestionChange={setQuestion}
        onSubmit={handleSubmit}
        loading={loading}
        error={error}
      />
    </section>
  );
}

export default ChatPage;
