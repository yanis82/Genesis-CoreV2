'use client';

import { Design, getStlDownloadUrl } from '@/lib/api';

export default function DesignCard({
  design,
  selected,
  missionId,
  rank,
  onSelect,
}: {
  design: Design;
  selected: boolean;
  missionId: string;
  rank: number;
  onSelect: () => void;
}) {
  const rotorLabel =
    typeof design.parameters.num_rotors === 'number'
      ? `${design.parameters.num_rotors} rotors / ${design.parameters.prop_diameter_inch ?? '?'}"`
      : `Design #${rank}`;

  return (
    <div
      className="panel"
      style={{
        minWidth: 240,
        padding: 10,
        borderColor: selected ? '#4f7cff' : '#223252',
        color: '#eaf0ff',
        background: selected ? '#142449' : '#0d172b',
      }}
    >
      <button onClick={onSelect} style={{ all: 'unset', cursor: 'pointer', display: 'block', width: '100%' }}>
        <strong>{rotorLabel}</strong>
        {'flight_time_min' in design.performance && (
          <div>Autonomie: {Number(design.performance.flight_time_min).toFixed(1)} min</div>
        )}
        {'max_load_kg' in design.performance && <div>Charge max: {Number(design.performance.max_load_kg).toFixed(0)} kg</div>}
        {'total_mass_kg' in design.performance && <div>Masse: {Number(design.performance.total_mass_kg).toFixed(2)} kg</div>}
      </button>
      <button
        onClick={() => {
          window.open(getStlDownloadUrl(missionId, rank), '_blank', 'noopener,noreferrer');
        }}
        style={{
          marginTop: 8,
          width: '100%',
          borderRadius: 8,
          border: 0,
          padding: '8px 10px',
          background: '#00a7bd',
          color: '#061018',
          fontWeight: 700,
        }}
      >
        Download STL
      </button>
    </div>
  );
}
