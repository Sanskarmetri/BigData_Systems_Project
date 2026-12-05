import { useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { getHealth } from '../api/client.js';
import Icon from './Icon.jsx';

const TITLES = {
  '/': 'Pipeline overview',
  '/hive': 'Hive sales analysis',
  '/kafka': 'Kafka traffic stream',
  '/flink': 'Flink patient monitoring',
  '/mongo': 'MongoDB product catalogue',
  '/analytics': 'Cloud log analytics',
};

export default function Topbar({ onOpenNav }) {
  const { pathname } = useLocation();
  const [apiState, setApiState] = useState('checking');

  useEffect(() => {
    let cancelled = false;
    getHealth()
      .then(() => { if (!cancelled) setApiState('online'); })
      .catch(() => { if (!cancelled) setApiState('offline'); });
    return () => { cancelled = true; };
  }, []);

  const statusLabel = {
    checking: 'Checking API',
    online: 'API connected',
    offline: 'API unavailable',
  }[apiState];

  return (
    <header className="topbar">
      <button
        type="button"
        className="icon-btn menu-btn"
        onClick={onOpenNav}
        aria-label="Open navigation"
      >
        <Icon name="menu" size={20} />
      </button>

      <div className="topbar-context">
        <span className="topbar-eyebrow">Workspace / Evidence explorer</span>
        <span className="topbar-title">{TITLES[pathname] || 'Not found'}</span>
      </div>

      <div className="topbar-actions">
        <span className={`api-status ${apiState}`} aria-live="polite">
          <span className="status-dot" aria-hidden="true" />
          {statusLabel}
        </span>
        <span className="snapshot-pill">
          <Icon name="shield" size={14} />
          Stored evidence
        </span>
        <a
          className="icon-btn github-link"
          href="https://github.com/Sanskarmetri/BigData_Systems_Project"
          target="_blank"
          rel="noreferrer"
          aria-label="Open the GitHub repository"
          title="GitHub repository"
        >
          <Icon name="external" size={18} />
        </a>
      </div>
    </header>
  );
}
