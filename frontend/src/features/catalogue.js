const groups = [
['Education',4,'Quiz revision planner|Peer tutoring scheduler|Course prerequisite explorer|Accessible lecture notes|Student study journal|Lab equipment booking|Reading progress tracker|Classroom feedback board|Scholarship eligibility finder|Learning resource library'],
['Environment',13,'Campus energy monitor|Household carbon diary|Community recycling map|Air quality explorer|Tree care scheduler|Food waste tracker|Water leak reporting|Rainwater harvesting planner|Repair and reuse directory|Sustainable commute planner'],
['Wellbeing',3,'Medication reminder journal|Clinic appointment scheduler|Sleep habit journal|Campus wellbeing resources|Accessible exercise planner|Blood donation coordinator|Hydration habit tracker|Caregiver task organiser|Health education quiz|Community walking groups'],
['Agriculture',2,'Crop rotation planner|Farm expense ledger|Irrigation schedule planner|Soil test record manager|Local produce marketplace|Seed inventory tracker|Crop disease image explorer|Harvest planning calendar|Farm weather dashboard|Food storage temperature log'],
['Accessibility',10,'Step-free campus map|Keyboard navigation auditor|Accessible event checklist|Alt text review queue|Colour contrast checker|Assistive device directory|Caption correction workspace|Accessible transport feedback|Plain language document helper|Inclusive classroom survey'],
['Community',11,'Neighbourhood issue reporting|Volunteer shift planner|Community event calendar|Public facility directory|Library lending manager|Disaster resource directory|Lost and found portal|Community tool lending|Local heritage map|Public transport feedback'],
['Data science',9,'Retail demand forecasting|Student learning analytics|Bike rental demand explorer|Electricity usage forecasting|Rainfall trend analysis|Product review sentiment explorer|Public spending dashboard|Traffic incident analysis|Library borrowing analytics|Customer support topic explorer'],
['Web development',8,'Student portfolio builder|Internship application tracker|Freelancer invoice manager|Campus club management|Small business stock tracker|Team meeting action tracker|Equipment reservation portal|Appointment waitlist manager|Expense sharing workspace|Job skills learning planner'],
['Security education',16,'Password hygiene learning lab|Phishing awareness quiz|Account permission review|Personal data inventory|Secure coding checklist|Privacy policy comparison|Device update reminder|Incident reporting workspace|Backup restoration checklist|File integrity monitor'],
['Productivity',12,'Final-year project tracker|Research reading organiser|Meeting availability planner|Personal budget journal|Deadline planning calendar|Team decision journal|Document review workflow|Knowledge base search|Focus session tracker|Reusable checklist builder']
];
export const catalogue=groups.flatMap(([domain,sdg,titles],g)=>titles.split('|').map((title,i)=>({
 id:g*10+i+1,title,domain,sdg,difficulty:i<3?'Beginner':i<8?'Intermediate':'Advanced',
 problem:'Improve access to organised information and workflows for '+title.toLowerCase()+'.',
 abstract:'Build a prototype for '+title.toLowerCase()+'. Begin with synthetic or openly licensed data. Define the main user task, implement a focused workflow and evaluate it against expected results.',
 features:['Define user needs and data requirements','Implement the main workflow','Validate outcomes with sample tasks']
})));
