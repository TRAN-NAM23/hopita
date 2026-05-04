import { useState } from 'react';
import { loginUser, registerUser } from '../services/auth';

function AuthPage({ onAuthSuccess }) {
  const [mode, setMode] = useState('login');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [email, setEmail] = useState('');
  const [fullname, setFullname] = useState('');
  const [phone, setPhone] = useState('');
  const [role, setRole] = useState('Nhân sự');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async () => {
    setError('');
    setLoading(true);

    try {
      if (mode === 'register') {
        await registerUser(username, password, email, fullname, phone, role);
      }

      const data = await loginUser(username, password);
      onAuthSuccess({ username, role: data.role, token: data.access_token });
    } catch (err) {
      setError(err.response?.data?.detail || 'Đăng nhập/đăng ký thất bại.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <h2>{mode === 'login' ? 'Đăng nhập' : 'Đăng ký'}</h2>

        <div className="auth-toggle">
          <button
            type="button"
            className={mode === 'login' ? 'active' : ''}
            onClick={() => setMode('login')}
          >
            Đăng nhập
          </button>
          <button
            type="button"
            className={mode === 'register' ? 'active' : ''}
            onClick={() => setMode('register')}
          >
            Đăng ký
          </button>
        </div>

        <label>
          Tên đăng nhập
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder="Nhập username"
          />
        </label>

        <label>
          Mật khẩu
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Nhập password"
          />
        </label>

        {mode === 'register' && (
          <>
            <label>
              Email
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="Nhập email"
              />
            </label>

            <label>
              Họ tên
              <input
                value={fullname}
                onChange={(e) => setFullname(e.target.value)}
                placeholder="Nhập họ và tên"
              />
            </label>

            <label>
              Số điện thoại
              <input
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="Nhập số điện thoại"
              />
            </label>

            <label>
              Role
              <select value={role} onChange={(e) => setRole(e.target.value)}>
                <option value="Giám Đốc">Giám Đốc</option>
                <option value="Nhân sự">Nhân sự</option>
                <option value="Kinh Doanh">Kinh Doanh</option>
                <option value="Kỹ Thuật">Kỹ Thuật</option>
              </select>
            </label>
          </>
        )}

        <button type="button" onClick={handleSubmit} disabled={loading}>
          {loading ? 'Đang xử lý...' : mode === 'login' ? 'Đăng nhập' : 'Đăng ký'}
        </button>

        {error && <p className="form-error">{error}</p>}
      </div>
    </div>
  );
}

export default AuthPage;
