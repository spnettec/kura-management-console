import {createServer} from 'node:net';
import {spawn} from 'node:child_process';
import {readFileSync} from 'node:fs';
const gateway=readFileSync(new URL('../evidence/id',import.meta.url),'utf8').trim();
const children=new Set();
const server=createServer(socket=>{
  const child=spawn('docker',['--context','orbstack','exec','-i',gateway,'python3','-B','/srv/yofc-r203/cockpit-relay.py','9090'],
    {stdio:['pipe','pipe','ignore']});
  children.add(child);
  child.once('close',()=>{children.delete(child);socket.destroy();});
  child.once('error',()=>socket.destroy());
  socket.once('close',()=>child.kill());
  socket.on('error',()=>child.kill());
  child.stdin.on('error',()=>socket.destroy());
  socket.pipe(child.stdin);
  child.stdout.pipe(socket);
});
server.listen(19203,'127.0.0.1',()=>console.log('Cockpit relay on loopback'));
process.on('SIGTERM',()=>{
  server.close();
  for(const child of children) child.kill();
});
