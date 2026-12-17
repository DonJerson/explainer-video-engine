import {readFileSync,writeFileSync,mkdirSync} from 'node:fs'
import {execFileSync} from 'node:child_process'
mkdirSync('docs/stills',{recursive:true})
const rows=JSON.parse(readFileSync('docs/master.json','utf8'))
const shotFrames=[34,115,185,242,285]
const md=['# How can two wheels turn together and travel different distances?','A schematic demonstration on a fictional viaduct. The taper is enlarged to show the change in contact.']
for (let i=0;i<shotFrames.length;i++){
 const a=rows[Math.min(i,3)]
 const id=i===4?'viaduct':a.id
 execFileSync('ffmpeg',['-v','error','-y','-i','output/curve.mp4','-vf','select=eq(n\\,'+shotFrames[i]+'),scale=270:480','-frames:v','1','-q:v','2','docs/stills/'+id+'.jpg'])
 md.push('## '+(i===4?8.5:a.start).toFixed(1)+' s · '+['One axle','Two distances','Contact point','Rolling radius','Viaduct'][i],'!['+id+'](stills/'+id+'.jpg)')
 if(i<4)md.push('> '+a.text,a.visual+' '+a.mechanics)
 else md.push('The wheel close-up cuts to the whole train crossing the stone arches. The narration ends over the wide view.')
}
writeFileSync('docs/script.md',md.join('\n\n')+'\n')
