import React from 'react';
import { MemoryRouter } from 'react-router-dom';
import { render, screen, cleanup, fireEvent } from '@testing-library/react';
import { afterEach, it, expect, vi } from 'vitest';
import Discovery from '../pages/Discovery';
import { api } from '../services/api';

vi.mock('../services/api', () => ({ api: vi.fn() }));
afterEach(() => { cleanup(); vi.resetAllMocks(); });

it('labels local suggestions, filters by effort and restores the saved list', async () => {
  api.mockImplementation(async path => path === '/discovery/settings' ? { mock: true } : [{
    id: 1, model: 'mock-v1', created_at: '2026-12-26T00:00:00Z', preferences: { budget: 0 },
    ideas: [{ title: 'Study journal', hours: 32, capacity: 20, score: 46, skills: ['Python'], features: ['Notes'],
      matched: [], gaps: ['Python'], components: [0, 100, 50, 100], sdg: 4, difficulty: 'Beginner' }]
  }]);
  render(<MemoryRouter><Discovery/></MemoryRouter>);
  expect(await screen.findByText(/Mock mode/)).toBeTruthy();
  expect(await screen.findByText('Study journal')).toBeTruthy();
  expect(screen.getByText(/Over budget by 12 hours/)).toBeTruthy();
  const toggle = screen.getByRole('button', {name: 'View details'});
  expect(toggle.getAttribute('aria-expanded')).toBe('false');
  fireEvent.click(toggle);
  expect(screen.getByRole('meter', {name:'Skill fit'}).value).toBe(0);
  expect(screen.getByRole('button', {name:'Save project'})).toBeTruthy();
  fireEvent.click(toggle);
  expect(screen.queryByRole('meter')).toBeNull();
  fireEvent.change(screen.getByLabelText('Max hours'), { target: { value: '16' } });
  expect(screen.queryByText('Study journal')).toBeNull();
  fireEvent.click(screen.getByText('Clear filters'));
  expect(screen.getByText('Study journal')).toBeTruthy();
});

it('keeps profile setup accessible if generation fails', async () => {
  api.mockImplementation(async (path, options) => {
    if (options) throw new Error('Add an interest first.');
    return path === '/discovery/settings' ? { mock: true } : [];
  });
  render(<MemoryRouter><Discovery/></MemoryRouter>);
  await screen.findByText(/Mock mode/);
  fireEvent.click(screen.getByText('Generate ideas'));
  expect((await screen.findByRole('alert')).textContent).toContain('Add an interest');
  expect(screen.getByText('Review student profile').getAttribute('href')).toBe('/profile');
});
