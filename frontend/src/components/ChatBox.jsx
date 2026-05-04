import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import rehypeSanitize from 'rehype-sanitize'

function ChatBox({ history, question, onQuestionChange, onSubmit, loading, error }) {
  return (
    <div className="chat-card">
      <div className="chat-history">
        {history.map((message, index) => (
          <div key={index} className={`chat-message ${message.role}`}>
            <strong>{message.role === 'user' ? 'Bạn' : 'AI'}:</strong>
            <div className="chat-message-content">
              <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeSanitize]}>
                {message.content || ''}
              </ReactMarkdown>
            </div>
          </div>
        ))}
      </div>

      <div className="chat-input-panel">
        <textarea
          value={question}
          onChange={(event) => onQuestionChange(event.target.value)}
          placeholder="Nhập câu hỏi của bạn..."
          rows={3}
        />
        <button type="button" onClick={onSubmit} disabled={loading}>
          {loading ? 'Đang gửi...' : 'Gửi'}
        </button>
      </div>

      {error && <p className="form-error">{error}</p>}
    </div>
  );
}

export default ChatBox;
