import { NavLink } from 'react-router-dom';
import Icon from './Icon.jsx';

const WORKSPACE = [
  { to: '/', label: 'Overview', icon: 'grid', end: true },
];

const ACTIVITIES = [
  { to: '/hive', label: 'Hive Sales', short: '1', icon: 'database' },
  { to: '/kafka', label: 'Kafka Traffic', short: '2', icon: 'stream' },
  { to: '/flink', label: 'Flink Vitals', short: '3', icon: 'activity' },
  { to: '/mongo', label: 'MongoDB Records', short: '4', icon: 'layers' },
  { to: '/analytics', label: 'Cloud Logs', short: '5', icon: 'cloud' },
];

function NavItem({ item, onNavigate }) {
  return (
    <NavLink
      to={item.to}
      end={item.end}
      onClick={onNavigate}
      className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
    >
      <span className="nav-icon"><Icon name={item.icon} size={17} /></span>
      <span className="nav-label">{item.label}</span>
      {item.short ? <span className="nav-index">{item.short}</span> : null}
    </NavLink>
  );
}

export default function Navbar({ onNavigate }) {
  return (
    <nav className="nav" aria-label="Primary navigation">
      <div className="nav-group">
        <span className="nav-group-label">Workspace</span>
        {WORKSPACE.map((item) => <NavItem key={item.to} item={item} onNavigate={onNavigate} />)}
      </div>
      <div className="nav-group">
        <span className="nav-group-label">Activities</span>
        {ACTIVITIES.map((item) => <NavItem key={item.to} item={item} onNavigate={onNavigate} />)}
      </div>
    </nav>
  );
}
