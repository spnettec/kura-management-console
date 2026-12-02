import asyncio
import os
import socket
import sys
from contextlib import AsyncExitStack
from pathlib import Path
from asyncua import Client, Server, ua

async def main():
    script, stage, inputs = sys.argv[1:]
    env = os.environ.copy()
    async with AsyncExitStack() as servers:
        for label, value in [('A',14811),('B',14812)]:
            with socket.socket() as port_probe:
                port_probe.bind(('127.0.0.1',0))
                port = port_probe.getsockname()[1]
            server = Server()
            await server.init()
            server.set_endpoint(f'opc.tcp://127.0.0.1:{port}/r148')
            server.set_security_policy([ua.SecurityPolicyType.NoSecurity])
            ns = await server.register_namespace('urn:yofc:r148')
            assert ns == 2
            sample = await server.nodes.objects.add_variable(ua.NodeId('sample',ns), 'sample',
                                                    ua.Variant(value,ua.VariantType.Int32))
            await sample.set_writable()
            await servers.enter_async_context(server)
            env[f'R148_OPC_{label}_PORT'] = str(port)
            print('PEER',label,'127.0.0.1',port,'ns=2;s=sample',value,flush=True)
        child = await asyncio.create_subprocess_exec('bash',script,stage,inputs,env=env,start_new_session=True)
        try:
            code = await asyncio.wait_for(child.wait(), 90)
            if code == 0:
                for label, expected in [('A', 14821), ('B', 14822)]:
                    port = env[f'R148_OPC_{label}_PORT']
                    async with Client(f'opc.tcp://127.0.0.1:{port}/r148') as client:
                        actual = await client.get_node('ns=2;s=sample').read_value()
                        if actual != expected:
                            raise AssertionError(f'{label}: expected {expected}, read {actual}')
                        print('INDEPENDENT_READBACK', label, actual, flush=True)
            return code
        except TimeoutError:
            import signal
            os.killpg(child.pid,signal.SIGTERM)
            await child.wait()
            raise

sys.exit(asyncio.run(main()))
