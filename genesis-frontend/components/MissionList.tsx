'use client';

type MissionItem = {
  id: string;
  prompt: string;
  createdAt: string;
  designCount?: number;
};

export default function MissionList({ missions, onSelect }: { missions: MissionItem[]; onSelect: (id: string) => void }) {
  return (
    <div className="panel" style={{ marginTop: 12, padding: 12 }}>
      <h3 style={{ marginTop: 0 }}>Historique missions</h3>
      <div style={{ display: 'grid', gap: 8, maxHeight: 260, overflow: 'auto' }}>
        {missions.length === 0 && <small>Aucune mission pour le moment.</small>}
        {missions.map((mission) => (
          <button
            key={mission.id}
            onClick={() => onSelect(mission.id)}
            style={{ textAlign: 'left', background: '#111d34', color: '#e3ecff', border: '1px solid #2a3f65', borderRadius: 8, padding: 8 }}
          >
            <div style={{ fontSize: 12, opacity: 0.8 }}>{mission.createdAt}</div>
            <div>{mission.prompt.slice(0, 80)}...</div>
            {mission.designCount !== undefined && <small>{mission.designCount} design(s)</small>}
          </button>
        ))}
      </div>
    </div>
  );
}
