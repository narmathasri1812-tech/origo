import {describe,it,expect} from 'vitest';
import {completion,emptyProfile} from '../features/profile';
describe('profile completion',()=>{
  it('counts sections, not arbitrary statistics',()=>{
    expect(completion(emptyProfile).percent).toBe(0);
    expect(completion({...emptyProfile,skills:[{name:'Python',proficiency:'Beginner'}]}).percent).toBe(20);
  });
  it('supports a zero budget',()=>{
    const profile={...emptyProfile,full_name:'Student',institution:'College',degree:'B.Sc.',department:'CS',year:'3rd year',skills:[{name:'Python',proficiency:'Intermediate'}],interests:['ML'],domains:['Education'],career_goal:'Engineer',sdgs:[4],difficulty:'Beginner',weekly_hours:5,deadline:'2027-03-01',budget:0,team_size:1};
    expect(completion(profile)).toEqual({completed:5,total:5,percent:100});
  });
});
