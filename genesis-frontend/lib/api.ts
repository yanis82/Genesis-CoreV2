export type Design = {
  parameters: Record<string, number>;
  performance: Record<string, number | boolean | string | undefined>;
  scores?: Record<string, number>;
};

export type GenerateResponse = {
  mission_id: string;
  mission: {
    object_type: string;
    description: string;
    constraints: Array<{ name: string; target: number }>;
    priorities: string[];
  };
  designs: Design[];
  latency_sec: number;
  used_surrogate: boolean;
  engine: string;
};

export type MissionSummary = {
  mission_id: string;
  created_at: number;
  prompt: string;
  object_type?: string;
  design_count: number;
};

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000';

export async function generateMission(prompt: string, useSurrogate: boolean): Promise<GenerateResponse> {
  const response = await fetch(`${API_URL}/generate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ user_prompt: prompt, n_trials: 1000, pareto_size: 5, use_surrogate: useSurrogate }),
    cache: 'no-store',
  });

  if (!response.ok) {
    const error = await response.text();
    throw new Error(error || 'API generate failed');
  }

  return response.json() as Promise<GenerateResponse>;
}

export async function fetchMissions(): Promise<MissionSummary[]> {
  const response = await fetch(`${API_URL}/missions`, { cache: 'no-store' });
  if (!response.ok) return [];
  return response.json() as Promise<MissionSummary[]>;
}

export function getStlDownloadUrl(missionId: string, rank: number): string {
  return `${API_URL}/export/stl/${missionId}/${rank}`;
}
