export default function SectionCard({ title, extra, children }) {
  return (
    <div className="card">
      {(title || extra) && (
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12 }}>
          {title ? <h3>{title}</h3> : <span />}
          {extra}
        </div>
      )}
      {children}
    </div>
  );
}
