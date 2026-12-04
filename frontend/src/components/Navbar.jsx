import { NavLink } from 'react-router-dom';

/**
 * Sidebar navigation - kept as a separate component so App.jsx stays declarative.
 */
export default function Navbar() {
  const items = [
    { to: '/', label: 'Overview', end: true },
    { to: '/hive', label: '1 · Hive Sales' },
    { to: '/kafka', label: '2 · Kafka Traffic' },
    { to: '/flink', label: '3 · Flink Vitals' },
    { to: '/mongo', label: '4 · MongoDB Records' },
    { to: '/analytics', label: '5 · Cloud Logs' },
  ];
  return (
    <nav className="nav">
      {items.map((item) => (
        <NavLink
          key={item.to}
          to={item.to}
          end={item.end}
          className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
        >
          {item.label}
        </NavLink>
      ))}
    </nav>
  );
}
