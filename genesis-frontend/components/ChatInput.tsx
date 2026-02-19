'use client';

import { FormEvent, useState } from 'react';

export default function ChatInput({ onSubmit, loading }: { onSubmit: (prompt: string) => Promise<void>; loading: boolean }) {
  const [prompt, setPrompt] = useState('Je veux un drone de surveillance avec caméra 2kg et autonomie 30 minutes minimum.');

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (!prompt.trim() || loading) return;
    await onSubmit(prompt);
  };

  return (
    <form onSubmit={handleSubmit} className="panel" style={{ padding: 12, display: 'grid', gap: 8 }}>
      <label htmlFor="prompt">Prompt mission</label>
      <textarea
        id="prompt"
        value={prompt}
        onChange={(e) => setPrompt(e.target.value)}
        rows={6}
        style={{ background: '#0f1a2f', color: '#f1f5ff', border: '1px solid #2a3f65', borderRadius: 8, padding: 8 }}
      />
      <button type="submit" disabled={loading} style={{ background: '#4f7cff', color: 'white', border: 0, borderRadius: 8, padding: '10px 12px' }}>
        {loading ? 'Génération...' : 'Générer designs'}
      </button>
    </form>
  );
}
