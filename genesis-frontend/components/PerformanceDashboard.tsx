'use client';

import { Design } from '@/lib/api';

export default function PerformanceDashboard({ design }: { design: Design }) {
  const entries = Object.entries(design.performance)
    .filter(([, value]) => typeof value === 'number')
    .slice(0, 4);

  return (
    <div className="panel" style={{ padding: 12, display: 'grid', gridTemplateColumns: 'repeat(4, minmax(0, 1fr))', gap: 10 }}>
      {entries.map(([label, value]) => (
        <Metric key={label} label={label} value={Number(value)} />
      ))}
      {entries.length === 0 && <div>Aucune métrique numérique</div>}
    </div>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <div style={{ background: '#0e1730', borderRadius: 8, padding: 10, border: '1px solid #2d4169' }}>
      <small style={{ opacity: 0.7 }}>{label}</small>
      <div style={{ color: '#ecf3ff', fontWeight: 700 }}>{value.toFixed(2)}</div>
    </div>
  );
}
