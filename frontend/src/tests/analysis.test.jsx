import React from 'react';
import { render, screen, cleanup } from '@testing-library/react';
import { afterEach, it, expect, vi } from 'vitest';
import Analysis from '../pages/Analysis';
import { api } from '../services/api';

vi.mock('../services/api', () => ({ api: vi.fn() }));
afterEach(() => { cleanup(); vi.resetAllMocks(); });

const search = { search_id: 8, version: 1, results: [
  { source_id: 'github:demo/a', title: 'Practice planner', source_type: 'GitHub', url: 'https://github.com/demo/a' },
] };

it('links the matching record and leaves insufficient evidence unscored', async () => {
  api.mockImplementation(async path => path.endsWith('settings') ? { mock: true } : {
    version: 1, search_id: 8,
    similarity: { model: 'local-tfidf-v1', ranked: [{ source_id: 'github:demo/a', score: 0.66,
      band: 'moderate', matched: ['Practice'], differences: ['Feedback'], overlap: ['practice'] }] },
    innovation: { score: null, evidence_ids: ['github:demo/a'], model: 'mock-analysis-v1' },
  });
  render(<Analysis path="/projects/1" search={search} project={{ version: 1 }}/>);
  expect(await screen.findByText(/Incomplete assessment/)).toBeTruthy();
  expect(screen.getAllByRole('link')[0].getAttribute('href')).toBe('https://github.com/demo/a');
  expect(screen.getByText(/0.660/)).toBeTruthy();
  expect(screen.queryByText(/Provisional innovation index/)).toBeNull();
});

it('requires a fresh search after a revision', async () => {
  api.mockResolvedValue({ outdated: true, mock: true });
  render(<Analysis path="/projects/1" search={search} project={{ version: 2 }}/>);
  expect(await screen.findByText(/Previous analyses are outdated/)).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Compare evidence' })).toBeNull();
});
