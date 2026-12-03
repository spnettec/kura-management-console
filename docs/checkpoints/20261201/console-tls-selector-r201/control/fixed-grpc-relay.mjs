import { spawn } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:net';
import assert from 'node:assert/strict';

const root=new URL('../',import.meta.url);
const id=readFileSync(new URL('evidence/fixed-center-id',root),'utf8').trim();
assert.match(id,/^[0-9a-f]{64}$/);
const open=new Set();
const server=createServer(socket=>{
    const helper=spawn('docker',['--context','orbstack','exec','-i',id,'/bin/bash','-ec',
        'exec 3<>/dev/tcp/127.0.0.1/18444; cat <&3 & reader=$!; trap \'kill "$reader" 2>/dev/null || true\' EXIT; cat >&3; wait "$reader"'],
        {stdio:['pipe','pipe','ignore']});
    open.add(helper);
    helper.once('close',()=>{open.delete(helper);socket.destroy();});
    helper.on('error',()=>socket.destroy());
    helper.stdin.on('error',()=>socket.destroy());
    socket.on('error',()=>helper.kill());
    socket.on('close',()=>helper.kill());
    socket.pipe(helper.stdin);
    helper.stdout.pipe(socket);
});
const port=Number(new URL(readFileSync(new URL('evidence/grpc-origin',root),'utf8').trim()).port);
server.listen(port,'127.0.0.1',()=>{
    writeFileSync(new URL('evidence/fixed-grpc-origin',root),'https://localhost:'+server.address().port+'\n',{mode:0o600,flag:'wx'});
    writeFileSync(new URL('evidence/fixed-grpc-relay-pid',root),String(process.pid)+'\n',{mode:0o600,flag:'wx'});
});
process.once('SIGTERM',()=>{
    for(const helper of open)helper.kill();
    server.close();
});
