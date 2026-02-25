import { useState, useCallback } from 'react';
import Overview from './tabs/Overview';
import PnLAnalysis from './tabs/PnLAnalysis';
import InstrumentAnalysis from './tabs/InstrumentAnalysis';
import ExpiryAnalysis from './tabs/ExpiryAnalysis';
import RiskMetrics from './tabs/RiskMetrics';
import TradeLog from './tabs/TradeLog';

const TABS = ['Overview', 'P&L Analysis', 'Instrument Analysis', 'Expiry Analysis', 'Risk & Metrics', 'Trade Log'];
const API_URL = import.meta.env.DEV ? 'http://localhost:8000' : '';

function App() {
  const [data, setData] = useState(null);
  const [activeTab, setActiveTab] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleUpload = useCallback(async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setLoading(true);
    setError(null);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await fetch(`${API_URL}/api/analyze`, {
        method: 'POST',
        body: formData,
      });
      if (!res.ok) throw new Error(`Server error: ${res.status}`);
      const json = await res.json();
      if (json.error) throw new Error(json.error);
      setData(json);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    const file = e.dataTransfer.files?.[0];
    if (file) {
      const fakeEvent = { target: { files: [file] } };
      handleUpload(fakeEvent);
    }
  }, [handleUpload]);

  if (!data) {
    return (
      <div className="app-container">
        <div
          className="upload-zone"
          onDrop={handleDrop}
          onDragOver={(e) => e.preventDefault()}
          onClick={() => document.getElementById('file-input').click()}
        >
          <h2>Trade Analyser</h2>
          <p>Drop your Zerodha F&O tradebook CSV here, or click to browse</p>
          <input
            id="file-input"
            type="file"
            accept=".csv"
            onChange={handleUpload}
          />
          {loading && <p style={{ marginTop: 16, color: '#3b82f6' }}>Analyzing trades...</p>}
          {error && <p style={{ marginTop: 16, color: '#ef4444' }}>{error}</p>}
        </div>
      </div>
    );
  }

  const tabContent = [
    <Overview key="overview" data={data.overview} />,
    <PnLAnalysis key="pnl" data={data.pnl_analysis} />,
    <InstrumentAnalysis key="instrument" data={data.instrument_analysis} />,
    <ExpiryAnalysis key="expiry" data={data.expiry_analysis} />,
    <RiskMetrics key="risk" data={data.risk_metrics} />,
    <TradeLog key="log" data={data.trade_log} />,
  ];

  return (
    <div className="app-container">
      <div className="tab-nav">
        {TABS.map((tab, i) => (
          <button
            key={tab}
            className={`tab-btn ${i === activeTab ? 'active' : ''}`}
            onClick={() => setActiveTab(i)}
          >
            {tab}
          </button>
        ))}
      </div>
      {tabContent[activeTab]}
    </div>
  );
}

export default App;
