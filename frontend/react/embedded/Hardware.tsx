// SPDX-License-Identifier: EPL-2.0
/** A self-contained line drawing. No external assets, scripts or font requests. */
export function Hardware() {
  return <svg className="hardware" viewBox="0 0 520 286" fill="none" aria-hidden="true">
    <defs>
      <pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse">
        <circle cx="1" cy="1" r="0.9" fill="#7ec5ca" opacity=".5"/>
      </pattern>
      <linearGradient id="lid" x2=".5" y2="1">
        <stop stopColor="#315771"/><stop offset="1" stopColor="#163954"/>
      </linearGradient>
      <linearGradient id="face">
        <stop stopColor="#1a4461"/><stop offset="1" stopColor="#10304b"/>
      </linearGradient>
    </defs>
    <path fill="url(#dots)" d="M0 0H520V286H0z"/>
    <g stroke="#49c6bc" strokeWidth="1.5" strokeLinejoin="round">
      <path d="m220 169-154 69H18m238-64L74 260H37m203-116-89-43H43L8 84m276 60 151 69h47m-218-52 143 71h49m-119-96 106-51h44m-161 32 95-46h42" opacity=".8"/>
      {[[18,238],[37,260],[8,84],[482,213],[456,232],[487,85],[463,71]].map(([x,y]) =>
        <circle key={x} cx={x} cy={y} r="3.5" fill="#0b2c42"/>)}
    </g>
    <path d="M99 190 230 127l194 82-130 66Z" fill="#031829" opacity=".55"/>
    <g stroke="#8bb9ce" strokeWidth="1.4" strokeLinejoin="round">
      <path d="m105 107 125-59 181 73-124 61Z" fill="url(#lid)"/>
      <path d="M105 107v83l182 76v-84Z" fill="url(#face)"/>
      <path d="m287 182 124-61v84l-124 61Z" fill="#0d2c45"/>
      {Array.from({length: 15}, (_, i) => <path key={i} d="m0 0 117-55v-9L0-9Z"
        transform={"translate("+(111+i*11.9)+" "+(107+i*4.94)+")"} fill="url(#lid)" />)}
      {Array.from({length: 11}, (_, i) => <path key={i} d="m0 0 4-2v54l-4 2Z"
        transform={"translate("+(301+i*9.2)+" "+(190-i*4.48)+")"} fill="#051d31" strokeWidth=".8" opacity=".7" />)}
      <g transform="matrix(1,.416,0,1,105,107)">
        <path d="M10 13h47v16H10z" fill="#9bd5dc" strokeWidth="0"/>
        <text x="16" y="25" fill="#0a3147" stroke="none" fontWeight="850" fontSize="12" letterSpacing="1">YOFC</text>
        <path d="M10 42h33v25H10z" fill="#10696b"/>
        {[16,26,36].map(x => <circle key={x} cx={x} cy="54" r="3" fill="#112f42"/>)}
        {[54,94,134].map(x => <g key={x} transform={"translate("+x+" 38)"}>
          <path d="M0 0h34v32H0z" fill="#456779"/>
          <path d="M4 28V8h6V4h14v4h6v20Z" fill="#061d2a" stroke="none"/>
          {Array.from({length:6},(_,i) => <path key={i} d={"M"+(9+i*3)+" 20v8"} stroke="#f1c383"/>)}
          <path d="M3 4h4m20 0h4" stroke="#7ef0bc" strokeWidth="2.5"/>
        </g>)}
        {[114,132,150,168].map((x,i) => <circle key={x} cx={x} cy="20" r="3.3" stroke="none" fill={i===2?"#436a7f":"#61f0c1"}/>)}
      </g>
    </g>
  </svg>;
}
