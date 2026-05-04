function FileUpload({ file, onSelectFile, onUpload, loading }) {
  return (
    <div className="upload-card">
      <label className="file-label">
        Chọn tệp
        <input
          type="file"
          onChange={(event) => {
            const selected = event.target.files?.[0] || null;
            onSelectFile(selected);
          }}
        />
      </label>

      <div className="upload-actions">
        <span className="file-name">{file ? file.name : 'Chưa có tệp được chọn.'}</span>
        <button type="button" onClick={onUpload} disabled={loading}>
          {loading ? 'Đang upload...' : 'Upload'}
        </button>
      </div>
    </div>
  );
}

export default FileUpload;
