import { useState } from 'react';
import FileUpload from '../components/FileUpload';
import { uploadFile } from '../services/api';

function UploadPage({ user, onUploadComplete }) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [status, setStatus] = useState('');
  const [loading, setLoading] = useState(false);

  const handleUpload = async () => {
    if (!selectedFile) {
      setStatus('Vui lòng chọn tệp trước khi upload.');
      return;
    }

    setStatus('');
    setLoading(true);

    try {
      const result = await uploadFile(selectedFile);
      setStatus(`Tải lên thành công: ${result.filename}`);
      setSelectedFile(null);
      // persist attachment metadata so ChatPage can display it as a chat attachment
      try {
        const attach = { filename: result.filename, path: result.path };
        localStorage.setItem('initial_chat_attachment', JSON.stringify(attach));
      } catch (e) {
        // ignore storage errors
      }
      // trigger chat open with prefilled instruction
      if (onUploadComplete) onUploadComplete(result.filename);
    } catch (err) {
      setStatus('Tải lên thất bại. Vui lòng thử lại.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="page-section">
      <div className="page-meta">
        <h2>Upload File</h2>
        <p>Người dùng: <strong>{user.username}</strong> · role: <strong>{user.role}</strong></p>
      </div>
      <FileUpload
        file={selectedFile}
        onSelectFile={setSelectedFile}
        onUpload={handleUpload}
        loading={loading}
      />
      {status && <p className="status-message">{status}</p>}
    </section>
  );
}

export default UploadPage;
