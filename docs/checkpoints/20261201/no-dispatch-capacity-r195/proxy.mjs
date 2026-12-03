import {createServer} from 'node:http';
import {spawn} from 'node:child_process';
import {readFileSync, writeFileSync} from 'node:fs';
const root=new URL('../',import.meta.url);
const id=readFileSync(new URL('evidence/id',root),'utf8').trim();
if(!/^[a-f0-9]{64}$/.test(id)) throw new Error('Invalid isolated container');
const transports=new Set();
const server=createServer((_,response)=>response.writeHead(405).end());
server.on('connect',(request,socket,head)=>{
    const match=/^(?:r195-gateway\.test:(443)|localhost:(9443))$/.exec(request.url);
    if(!match){socket.end('HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n');return;}
    const child=spawn('docker',['--context','orbstack','exec','-i',id,'python3','-B','/srv/yofc-r195/relay.py',(match[1]||match[2])],
        {stdio:['pipe','pipe','ignore']});
    transports.add(child);
    child.once('close',()=>{transports.delete(child);socket.destroy();});
    child.once('error',()=>socket.destroy());
    child.stdin.on('error',()=>socket.destroy());
    socket.once('close',()=>child.kill());
    socket.on('error',()=>child.kill());
    socket.write('HTTP/1.1 200 Connection Established\r\n\r\n');
    if(head.length)child.stdin.write(head);
    socket.pipe(child.stdin);
    child.stdout.pipe(socket);
});
server.listen(0,'127.0.0.1',()=>{
    writeFileSync(new URL('private/proxy-port',root),String(server.address().port)+'\n',{mode:0o600,flag:'wx'});
});
process.once('SIGTERM',()=>{
    for(const child of transports)child.kill();
    server.close();
});
