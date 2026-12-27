export const emptyProfile = {
  full_name:'', institution:'', degree:'', department:'', year:'', skills:[], interests:[], domains:[],
  career_goal:'', sdgs:[], difficulty:'', weekly_hours:null, deadline:'', budget:null, team_size:null
};
export const sections = [
  {label:'Personal & academic', complete:p=>[p.full_name,p.institution,p.degree,p.department,p.year].every(Boolean), anchor:'academic'},
  {label:'Technical skills', complete:p=>p.skills.length>0, anchor:'skills'},
  {label:'Interests & domains', complete:p=>p.interests.length>0 && p.domains.length>0, anchor:'interests'},
  {label:'Career & SDGs', complete:p=>Boolean(p.career_goal && p.sdgs.length), anchor:'goals'},
  {label:'Project preferences', complete:p=>Boolean(p.difficulty && p.weekly_hours && p.deadline && p.budget!==null && p.team_size), anchor:'constraints'}
];
export function completion(profile) {
  const completed = sections.filter(s=>s.complete(profile)).length;
  return {completed, total:sections.length, percent:Math.round(completed/sections.length*100)};
}
export const sdgLabels = [
  'No poverty','Zero hunger','Good health and well-being','Quality education','Gender equality','Clean water and sanitation',
  'Affordable and clean energy','Decent work and economic growth','Industry, innovation and infrastructure','Reduced inequalities',
  'Sustainable cities and communities','Responsible consumption and production','Climate action','Life below water','Life on land',
  'Peace, justice and strong institutions','Partnerships for the goals'
];
