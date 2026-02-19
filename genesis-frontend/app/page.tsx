'use client';

import { useEffect, useMemo, useState } from 'react';

import ChatInput from '@/components/ChatInput';
import DesignCard from '@/components/DesignCard';
import DroneViewer from '@/components/DroneViewer';
import MissionList from '@/components/MissionList';
import PerformanceDashboard from '@/components/PerformanceDashboard';
import { Design, fetchMissions, generateMission } from '@/lib/api';

type MissionHistory = {
  id: string;
  prompt: string;
  createdAt: string;
  designs: Design[];
  designCount?: number;
  engine?: string;
  usedSurrogate?: boolean;
  latencySec?: number;
};

export default function HomePage() {
  const [missions, setMissions] = useState<MissionHistory[]>([]);
  const [selectedMissionId, setSelectedMissionId] = useState<string | null>(null);
  const [selectedDesignIndex, setSelectedDesignIndex] = useState<number>(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [useSurrogate, setUseSurrogate] = useState(true);

  useEffect(() => {
    const loadMissions = async () => {
      const missionSummaries = await fetchMissions();
      if (!missionSummaries.length) return;
      setMissions(
        missionSummaries.map((item) => ({
          id: item.mission_id,
          prompt: item.prompt,
          createdAt: new Date(item.created_at * 1000).toLocaleString(),
          designs: [],
          designCount: item.design_count,
        })),
      );
      setSelectedMissionId(missionSummaries[0].mission_id);
    };
    void loadMissions();
  }, []);

  const selectedMission = useMemo(
    () => missions.find((mission) => mission.id === selectedMissionId) ?? null,
    [missions, selectedMissionId],
  );

  const selectedDesign = selectedMission?.designs[selectedDesignIndex] ?? null;

  const handleGenerate = async (prompt: string) => {
    setLoading(true);
    setError(null);

    try {
      const response = await generateMission(prompt, useSurrogate);
      const mission: MissionHistory = {
        id: response.mission_id,
        prompt,
        createdAt: new Date().toLocaleString(),
        designs: response.designs,
        engine: response.engine,
        usedSurrogate: response.used_surrogate,
        latencySec: response.latency_sec,
      };
      setMissions((previous) => [mission, ...previous]);
      setSelectedMissionId(mission.id);
      setSelectedDesignIndex(0);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erreur inconnue');
    } finally {
      setLoading(false);
    }
  };

  return (
    <main style={{ display: 'grid', gridTemplateColumns: '360px 1fr', minHeight: '100vh', gap: 10, padding: 10 }}>
      <aside style={{ display: 'grid', alignContent: 'start', gap: 10 }}>
        <ChatInput onSubmit={handleGenerate} loading={loading} />
        <label className="panel" style={{ display: 'flex', gap: 8, alignItems: 'center', padding: 10 }}>
          <input type="checkbox" checked={useSurrogate} onChange={(e) => setUseSurrogate(e.target.checked)} />
          Mode Ultra-Rapide (IA Surrogate)
        </label>
        <MissionList
          missions={missions.map((mission) => ({
            id: mission.id,
            prompt: mission.prompt,
            createdAt: mission.createdAt,
            designCount: mission.designs.length || mission.designCount,
          }))}
          onSelect={(id) => {
            setSelectedMissionId(id);
            setSelectedDesignIndex(0);
          }}
        />
        {selectedMission && (
          <div className="panel" style={{ padding: 10, fontSize: 13 }}>
            Engine: <strong>{selectedMission.engine ?? 'n/a'}</strong><br />
            Surrogate: <strong>{selectedMission.usedSurrogate ? 'ON' : 'OFF'}</strong><br />
            Latence: <strong>{selectedMission.latencySec?.toFixed(3) ?? 'n/a'} s</strong>
          </div>
        )}
        {error && (
          <div className="panel" style={{ padding: 10, borderColor: '#7a3030', color: '#ffb3b3' }}>
            {error}
          </div>
        )}
      </aside>

      <section style={{ display: 'grid', gridTemplateRows: 'auto 1fr auto', gap: 10, minHeight: 0 }}>
        {selectedDesign ? (
          <PerformanceDashboard design={selectedDesign} />
        ) : (
          <div className="panel" style={{ padding: 12 }}>Lancez une mission pour afficher les métriques de performance.</div>
        )}

        <div style={{ minHeight: 420 }}>
          <DroneViewer design={selectedDesign} />
        </div>

        <div style={{ display: 'flex', gap: 10, overflowX: 'auto', paddingBottom: 4 }}>
          {(selectedMission?.designs ?? []).map((design, index) => (
            <DesignCard
              key={`${design.parameters.num_rotors ?? design.parameters.table_length_m ?? 0}-${index}`}
              missionId={selectedMission.id}
              rank={index + 1}
              design={design}
              selected={index === selectedDesignIndex}
              onSelect={() => setSelectedDesignIndex(index)}
            />
          ))}
        </div>
      </section>
    </main>
  );
}
