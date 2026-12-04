export function Loading({ what = 'results' }) {
  return <div className="loading">Loading {what}…</div>;
}

export function ErrorBox({ message }) {
  return (
    <div className="error-box">
      <strong>Could not load data.</strong> {message}
      <div className="small" style={{ marginTop: 6 }}>
        Is the backend running? <span className="mono">cd backend &amp;&amp; uvicorn main:app --port 8000</span>
        <br />
        Have the activities been executed? See the project README.
      </div>
    </div>
  );
}

export function Empty({ message }) {
  return <div className="empty">{message}</div>;
}
