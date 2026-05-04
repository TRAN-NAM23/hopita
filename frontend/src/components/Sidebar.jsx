import { useEffect, useState } from 'react';
import { fetchConversations } from '../services/api';

function Sidebar({ onSelectConversation, onNewConversation }) {
  const [convos, setConvos] = useState([]);
  const [selected, setSelected] = useState(null);

  useEffect(() => {
    let mounted = true;
    const load = async () => {
      try {
        const res = await fetchConversations();
        if (!mounted) return;
        setConvos(res.conversations || []);
        const sel = localStorage.getItem('selected_conversation_id');
        if (sel) setSelected(sel);
      } catch (e) {
        // ignore
      }
    };
    load();
    const interval = setInterval(load, 60000); // refresh every minute
    return () => { mounted = false; clearInterval(interval); };
  }, []);

  const handleSelect = (id) => {
    setSelected(id);
    localStorage.setItem('selected_conversation_id', id);
    if (onSelectConversation) onSelectConversation(id);
  };

  const handleNew = () => {
    // clear selected and tell app/chat to start new conversation
    setSelected(null);
    localStorage.removeItem('selected_conversation_id');
    localStorage.setItem('start_new_conversation', '1');
    if (onNewConversation) onNewConversation();
  };

  return (
    <aside className="sidebar">
      <div className="sidebar-top" style={{padding: '0 0.75rem 1rem 0.75rem'}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 12}}>
          <div className="logo-circle" style={{width:36,height:36,borderRadius:8,background:'#1d4ed8',color:'white',display:'flex',alignItems:'center',justifyContent:'center',fontWeight:700}}>G</div>
          <div style={{flex:1}}>
            <div style={{fontWeight:700}}>Gemini</div>
            <div style={{fontSize:12,color:'#6b7280'}}>Mục đích Trợ lý AI</div>
          </div>
          <div className="avatar" style={{width:34,height:34,borderRadius:20,background:'#e2e8f0',display:'flex',alignItems:'center',justifyContent:'center'}}>N</div>
        </div>
        <button className="new-convo-button" onClick={handleNew} style={{marginTop:12,padding:'8px 12px',borderRadius:10,background:'#eef2ff',border:'none',width:'100%',textAlign:'left',fontWeight:700}}>＋ Cuộc trò chuyện mới</button>
      </div>

      <div className="sidebar-section" style={{padding:'0 0.75rem'}}>
        <h4 style={{margin:'8px 0',color:'#475569'}}>Cuộc trò chuyện</h4>
        <ul className="convo-list">
          {convos.map((c) => {
            const active = selected === c.id;
            return (
              <li key={c.id} className={`convo-item ${active ? 'active' : ''}`} onClick={() => handleSelect(c.id)}>
                <div style={{display:'flex',alignItems:'center',gap:8}}>
                  <div style={{width:36,height:36,borderRadius:8,background: active ? '#1d4ed8' : '#eef2ff',color: active ? 'white' : '#1d4ed8',display:'flex',alignItems:'center',justifyContent:'center',fontWeight:700}}>C</div>
                  <div>
                    <div className="convo-title">{c.question ? c.question.slice(0,60) : 'Không có tiêu đề'}</div>
                    <div className="convo-meta">{c.created_at ? new Date(c.created_at).toLocaleString() : ''}</div>
                  </div>
                </div>
              </li>
            );
          })}
        </ul>
      </div>
    </aside>
  );
}

export default Sidebar;
