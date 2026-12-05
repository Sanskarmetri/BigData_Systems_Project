import { useEffect, useState } from 'react';
import { Link, Route, Routes, useLocation } from 'react-router-dom';
import Navbar from './src/components/Navbar.jsx';
import Topbar from './src/components/Topbar.jsx';
import Icon from './src/components/Icon.jsx';
import Dashboard from './src/pages/Dashboard.jsx';
import HiveSales from './src/pages/HiveSales.jsx';
import KafkaTraffic from './src/pages/KafkaTraffic.jsx';
import FlinkPatients from './src/pages/FlinkPatients.jsx';
import MongoRecords from './src/pages/MongoRecords.jsx';
import CloudAnalytics from './src/pages/CloudAnalytics.jsx';

export default function App() {
  const { pathname } = useLocation();
  const [navOpen, setNavOpen] = useState(false);

  useEffect(() => {
    setNavOpen(false);
  }, [pathname]);

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">Skip to main content</a>

      <aside id="sidebar" className={`sidebar${navOpen ? ' open' : ''}`} aria-label="Sidebar">
        <div className="brand">
          <img className="brand-mark" src="/logo.svg" alt="" width="42" height="42" />
          <div>
            <div className="brand-title">Big Data Systems</div>
            <div className="brand-sub">Evidence dashboard</div>
          </div>
        </div>

        <Navbar onNavigate={() => setNavOpen(false)} />

        <div className="sidebar-foot">
          <span className="sidebar-foot-kicker">Read-only presentation</span>
          <span>FastAPI · React · Recharts</span>
          <span className="sidebar-foot-mode">Stored results, never live claims</span>
        </div>
      </aside>

      {navOpen ? (
        <button
          type="button"
          className="nav-scrim"
          aria-label="Close navigation"
          onClick={() => setNavOpen(false)}
        />
      ) : null}

      <div className="app-body">
        <Topbar onOpenNav={() => setNavOpen(true)} />
        <main id="main-content" className="content">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/hive" element={<HiveSales />} />
            <Route path="/kafka" element={<KafkaTraffic />} />
            <Route path="/flink" element={<FlinkPatients />} />
            <Route path="/mongo" element={<MongoRecords />} />
            <Route path="/analytics" element={<CloudAnalytics />} />
            <Route
              path="*"
              element={
                <div className="card empty-page">
                  <span className="empty-icon"><Icon name="alert" size={22} /></span>
                  <h2>Page not found</h2>
                  <p className="muted">Use the sidebar to open one of the five activities.</p>
                  <Link className="button button-secondary" to="/">Back to overview</Link>
                </div>
              }
            />
          </Routes>
        </main>
      </div>
    </div>
  );
}
