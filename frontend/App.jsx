import { Routes, Route } from 'react-router-dom';
import Navbar from './src/components/Navbar.jsx';
import Dashboard from './src/pages/Dashboard.jsx';
import HiveSales from './src/pages/HiveSales.jsx';
import KafkaTraffic from './src/pages/KafkaTraffic.jsx';
import FlinkPatients from './src/pages/FlinkPatients.jsx';
import MongoRecords from './src/pages/MongoRecords.jsx';
import CloudAnalytics from './src/pages/CloudAnalytics.jsx';

export default function App() {
  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">BD</span>
          <div>
            <div className="brand-title">Big Data Systems</div>
            <div className="brand-sub">Pipeline Dashboard</div>
          </div>
        </div>

        <Navbar />

        <div className="sidebar-foot">
          macOS · Apple Silicon<br />
          FastAPI + React + Recharts
        </div>
      </aside>

      <main className="content">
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
              <div className="card">
                <h2>Page not found</h2>
                <p>Use the sidebar to open one of the five activities.</p>
              </div>
            }
          />
        </Routes>
      </main>
    </div>
  );
}
