import React from 'react';
import { it,expect,vi } from 'vitest';
import { render,screen,fireEvent,cleanup } from '@testing-library/react';
import ProjectCatalogue from '../components/ProjectCatalogue';
import { catalogue } from '../features/catalogue';
it('browses 100 unique ideas, searches and passes the selected brief to saving',()=>{
 expect(catalogue.length).toBe(100);
 expect(new Set(catalogue.map(p=>p.title)).size).toBe(100);
 const save=vi.fn();
 render(<ProjectCatalogue save={save} busy={false}/>);
 expect(screen.getAllByRole('article').length).toBe(10);
 fireEvent.click(screen.getByText('Next projects'));
 expect(screen.getByText('Campus energy monitor')).toBeTruthy();
 fireEvent.change(screen.getByLabelText('Search catalogue'),{target:{value:'Retail demand'}});
 fireEvent.click(screen.getByRole('button',{name:'Save Retail demand forecasting'}));
 expect(save).toHaveBeenCalledWith(expect.objectContaining({title:'Retail demand forecasting',features:expect.any(Array)}));
 cleanup();
});
