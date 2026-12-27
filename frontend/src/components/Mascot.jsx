import React, { useId } from 'react';

const clay = {
  cocoa:['#f5d7c7','#ba8b74','#774735','#41231c'],
  cream:['#fffdf8','#f5e9dd','#dec4b2','#bd9380'],
  gold:['#fff9cf','#ffdc88','#ffb446','#ce772a'],
  eye:['#929599','#57575b','#373436','#252124'],
  nose:['#cca69c','#a77567','#784739','#533028']
};

export default function Mascot({ pose='wave', size=56 }) {
  const id = useId();
  const fill = name => 'url(#' + id + name + ')';
  const wave = pose === 'wave';
  const think = pose === 'think';
  return <svg className="palo" aria-hidden="true" width={size} height={size} viewBox="0 0 160 160">
    <defs>
      {Object.entries(clay).map(([name, colors]) =>
        <radialGradient id={id+name} key={name} cx="32%" cy="18%" r="87%">
          {colors.map((color,i) => <stop key={color} offset={[0,.48,.83,1][i]} stopColor={color}/>)}
        </radialGradient>)}
    </defs>
    <g fill={fill('cocoa')}>
      <ellipse cx="59" cy="137" rx="16" ry="20"/>
      <ellipse cx="91" cy="137" rx="16" ry="20"/>
      <ellipse cx="75" cy="112" rx="37" ry="33"/>
      <ellipse fill={fill('cream')} cx="74" cy="120" rx="25" ry="19"/>
      <g className={wave ? 'palo-arm' : undefined}>
        <ellipse cx={wave?123:106} cy={wave?97:116} rx="14" ry={wave?31:23} transform={wave?'rotate(51 123 97)':'rotate(-18 106 116)'}/>
      </g>
      <g transform={wave?'rotate(-11 75 83)':think?'rotate(9 75 83)':''}>
        <ellipse cx="20" cy="58" rx="10" ry="14"/>
        <ellipse cx="130" cy="58" rx="10" ry="14"/>
        <path d="M75 7C111 7 128 27 132 61Q138 105 75 105Q12 105 18 61C22 27 39 7 75 7"/>
        <path fill={fill('cream')} d="M75 16C106 16 118 36 121 62Q125 96 75 96Q25 96 29 62C32 36 44 16 75 16"/>
        <path fill={fill('gold')} d="M51 19Q51 6 75 3Q96 4 99 16Q99 20 90 18Q92 28 82 24Q75 20 67 24Q58 26 60 18Q51 22 51 19"/>
        <g fill={fill('eye')} transform={think?'translate(3 -3)':''}>
          <rect x="51" y="46" width="11" height="15" rx="5.5"/>
          <rect x="88" y="46" width="11" height="15" rx="5.5"/>
        </g>
        <ellipse fill={fill('nose')} cx="75" cy="66" rx="11" ry="6"/>
        <path d={think?'M65 81Q75 75 85 81':'M64 78Q75 85 86 78'} stroke="#b38877" strokeWidth="2" fill="none" strokeLinecap="round"/>
      </g>
      <ellipse cx={think?55:43} cy={think?99:114} rx="15" ry="22" transform={think?'rotate(53 55 99)':'rotate(23 43 114)'}/>
    </g>
  </svg>;
}
