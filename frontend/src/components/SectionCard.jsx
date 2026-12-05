export default function SectionCard({ title, subtitle, extra, children, className = '' }) {
  return (
    <section className={`card${className ? ` ${className}` : ''}`}>
      {(title || extra) && (
        <div className="section-head">
          <div>
            {title ? <h3>{title}</h3> : null}
            {subtitle ? <p className="section-subtitle">{subtitle}</p> : null}
          </div>
          {extra ? <div className="section-extra">{extra}</div> : null}
        </div>
      )}
      {children}
    </section>
  );
}
