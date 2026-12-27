import React from 'react';
import { afterEach, expect, it, vi } from 'vitest';
import { MemoryRouter } from 'react-router-dom';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { Roadmap } from '../pages/Planning';
import { Documents } from '../pages/Assistance';
import { api } from '../services/api';

vi.mock('../services/api', () => ({ api: vi.fn(), base: '/api/v1' }));
afterEach(() => { cleanup(); vi.resetAllMocks(); });

it('shows zero progress and directs students to create a plan', async () => {
  api.mockImplementation(async path => path.endsWith('settings') ? { mock: true } :
    { progress: { total: 0, percent: 0 }, tasks: [], can_generate: false });
  render(<MemoryRouter><Roadmap path="/projects/1"/></MemoryRouter>);
  expect(await screen.findByText('No tasks yet')).toBeTruthy();
  expect(screen.getByRole('progressbar').value).toBe(0);
  expect(screen.getByRole('link').getAttribute('href')).toContain('view=plan');
});

it('keeps edits when a save fails and hides exports of the old content', async () => {
  api.mockImplementation(async (path, request) => {
    if (request) throw new Error('Please retry');
    return path.endsWith('settings') ? { mock: true } :
      [{ id: 7, version: 1, body: 'First draft', revision: 1, created_at: '2026-12-26' }];
  });
  render(<Documents path="/projects/1" project={{ version: 1 }}/>);
  expect(await screen.findByText('First draft')).toBeTruthy();
  fireEvent.click(screen.getByText('Edit'));
  const editor = screen.getByRole('textbox', {name:'Document text'});
  expect(screen.getByRole('link',{name:'Download PDF'}).getAttribute('href')).toContain('/documents/7/export?format=pdf');
  fireEvent.change(editor, { target: { value: 'Edited' } });
  fireEvent.click(screen.getByText('Save new version'));
  expect((await screen.findByRole('alert')).textContent).toContain('Please retry');
  expect(editor.value).toBe('Edited');
  expect(screen.queryByRole('link',{name:'Download PDF'})).toBeNull();
});

it('previews Markdown edits safely and saves the new version', async () => {
  const row = { id: 7, version: 1, body: 'First draft', revision: 1, created_at: '2026-12-26' };
  api.mockImplementation(async (path, request) => {
    if (request) return {...row, id:8, version:2, body:request.body.body};
    return path.endsWith('settings') ? {mock:true} : [row];
  });
  render(<Documents path="/projects/1" project={{version:1}}/>);
  fireEvent.click(await screen.findByText('Edit'));
  fireEvent.change(screen.getByRole('textbox'), {target:{value:'## Objectives\n- <img src=x>'}});
  fireEvent.click(screen.getByText('Preview'));
  expect(screen.getByRole('heading',{name:'Objectives'})).toBeTruthy();
  expect(screen.getByRole('listitem').textContent).toBe('<img src=x>');
  expect(screen.getByLabelText('Version history').disabled).toBe(true);
  fireEvent.click(screen.getByText('Save new version'));
  expect(await screen.findByText('Saved version 2')).toBeTruthy();
  fireEvent.change(screen.getByLabelText('Version history'), {target:{value:'1'}});
  expect(screen.getByText('First draft')).toBeTruthy();
});
