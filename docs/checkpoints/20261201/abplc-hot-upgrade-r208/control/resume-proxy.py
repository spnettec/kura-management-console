"""Transparent loopback TCP relay: records complete EtherNet/IP frames without changing bytes."""
import asyncio,json,os,signal,struct,time
from pathlib import Path
out=Path('/var/lib/yofc-r208-resume-proxy/frames.jsonl')
sequence=0
async def handle(reader,writer):
 global sequence
 sequence+=1;connection=sequence
 backend_reader,backend_writer=await asyncio.open_connection('127.0.0.1',44818)
 async def pump(source,target,direction):
  pending=b''
  while data:=await source.read(65536):
   target.write(data);await target.drain();pending+=data
   while len(pending)>=24:
    command,length,session,status,context,options=struct.unpack('<HHII8sI',pending[:24])
    assert length<=65511
    if len(pending)<24+length:break
    frame,pending=pending[:24+length],pending[24+length:]
    with out.open('a') as stream:
     stream.write(json.dumps(dict(time_ns=time.time_ns(),connection=connection,direction=direction,command=command,length=length,session=session,status=status,context=context.hex(),options=options,hex=frame.hex()))+'\n')
  if pending:
   with out.open('a') as stream:stream.write(json.dumps(dict(connection=connection,direction=direction,incomplete=pending.hex()))+'\n')
  target.close()
 tasks=[asyncio.create_task(pump(reader,backend_writer,'product-to-peer')),asyncio.create_task(pump(backend_reader,writer,'peer-to-product'))]
 try:await asyncio.gather(*tasks)
 finally:
  backend_writer.close();writer.close()
async def main():
 server=await asyncio.start_server(handle,'127.0.0.1',44819)
 async with server:await server.serve_forever()
asyncio.run(main())
