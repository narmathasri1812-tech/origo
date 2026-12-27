import React from 'react';
import {render,screen,cleanup} from '@testing-library/react';
import {afterEach,describe,it,expect} from 'vitest';
import Field from '../components/Field';
afterEach(cleanup);
describe('accessible field',()=>{
  it('connects labels, hints and errors',()=>{
    render(<Field label="Email" id="email" hint="College email is accepted" error="Enter a valid email"><input type="email"/></Field>);
    const input=screen.getByRole('textbox',{name:'Email'});
    expect(input.getAttribute('aria-invalid')).toBe('true');
    expect(input.getAttribute('aria-describedby')).toBe('email-hint email-error');
  });
});
