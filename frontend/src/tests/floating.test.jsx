import React from 'react';
import { MemoryRouter } from 'react-router-dom';
import { expect, it, vi } from 'vitest';
import { render, fireEvent, screen, cleanup } from '@testing-library/react';
import FloatingAssistant, { command } from '../components/FloatingAssistant';
import { api } from '../services/api';

vi.mock('../services/api', () => ({ api: vi.fn() }));

it('distinguishes explicit generation requests from questions and unsupported actions', () => {
  expect(command('Can you generate my project plan?')).toEqual({generate:'plan'});
  expect(command('create documentation')).toEqual({generate:'documents'});
  expect(command('open roadmap')).toEqual({open:'roadmap'});
  expect(command('How do I generate a plan?')).toBeNull();
  expect(command('delete my project')).toBeNull();
});

it('only writes to the selected project after confirmation', async () => {
  HTMLDialogElement.prototype.showModal = function () { this.open = true; };
  HTMLDialogElement.prototype.close = function () { this.open = false; };
  api.mockImplementation(async path => {
    if (path === '/projects') return [{id:42,title:'Example',version:2}];
    if (path.endsWith('settings')) return {mock:true};
    return [];
  });
  render(<MemoryRouter initialEntries={['/projects/42']}><FloatingAssistant/></MemoryRouter>);
  fireEvent.click(screen.getByLabelText('Open floating assistant'));
  fireEvent.click(await screen.findByText('Plan'));
  fireEvent.click(screen.getByText('Cancel'));
  expect(api.mock.calls.some(([,opts]) => opts?.method === 'POST')).toBe(false);
  fireEvent.click(screen.getByText('Documents'));
  fireEvent.click(screen.getByText('Confirm generation'));
  expect((await screen.findByText('Open Documents')).getAttribute('href')).toBe('/projects/42?view=documents');
  expect(api).toHaveBeenCalledWith('/projects/42/documents',expect.objectContaining({method:'POST'}));
  cleanup();
});
