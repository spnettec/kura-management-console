import asyncio
import os
import socket
import sys
from contextlib import AsyncExitStack
from pathlib import Path
from asyncua import Server, ua

async def main():
    script, stage, inputs = sys.argv[1:]
    env = os.environ.copy()
    async with AsyncExitStack() as servers:
        for label, value in [('A',14701),('B',14702)]:
            with socket.socket() as port_probe:
                port_probe.bind(('127.0.0.1',0))
                port = port_probe.getsockname()[1]
            server = Server()
            await server.init()
            server.set_endpoint(f'opc.tcp://127.0.0.1:{port}/r147')
            server.set_security_policy([ua.SecurityPolicyType.NoSecurity])
            ns = await server.register_namespace('urn:yofc:r147')
            assert ns == 2
            await server.nodes.objects.add_variable(ua.NodeId('sample',ns), 'sample',
                                                    ua.Variant(value,ua.VariantType.Int32))
            await servers.enter_async_context(server)
            env[f'R147_OPC_{label}_PORT'] = str(port)
            print('PEER',label,'127.0.0.1',port,'ns=2;s=sample',value,flush=True)
        child = await asyncio.create_subprocess_exec('bash',script,stage,inputs,env=env,start_new_session=True)
        try:
            return await asyncio.wait_for(child.wait(),90)
        except TimeoutError:
            import signal
            os.killpg(child.pid,signal.SIGTERM)
            await child.wait()
            raise

sys.exit(asyncio.run(main()))
