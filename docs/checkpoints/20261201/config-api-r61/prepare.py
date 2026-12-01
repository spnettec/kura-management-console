import hashlib, os, subprocess as sp, tarfile
from pathlib import Path
ws=Path.cwd()
root=ws/'.management-restart-20261201/config-api-r61'
r50=root.parent/'message-api-r50'
src=root/'source/kura'
target=src/'kura-osgi-tests/target'
api=target/'it-bundles/org.eclipse.kura.api.jar'
cfg=target/'config-it-bundles/org.eclipse.kura.core.configuration.jar'
deb=next((r50/'artifacts').glob('kura_*.deb'))
def sha(blob): return hashlib.sha256(blob).hexdigest()
print('deb',deb.name,sha(deb.read_bytes()),flush=True)
matched=[]
with sp.Popen(['ar','-p',deb,'data.tar.gz'],stdout=sp.PIPE) as ar:
    with tarfile.open(fileobj=ar.stdout,mode='r|gz') as tf:
        for member in tf:
            for jar in [api,cfg]:
                if '/plugins/' in member.name and Path(member.name).name.startswith(jar.stem+'-') and member.name.endswith('.jar'):
                    digest=sha(tf.extractfile(member).read())
                    print(member.name,digest,flush=True)
                    assert digest==sha(jar.read_bytes())
                    matched.append(jar)
    ar.stdout.read()
    assert ar.wait()==0
assert sorted(matched)==sorted([api,cfg])
osgi=r50/'maven/org/eclipse/platform/org.eclipse.osgi/3.21.0/org.eclipse.osgi-3.21.0.jar'
annotations=list((r50/'maven').rglob('org.osgi.annotation.versioning-*.jar'))
jdk=Path('/Library/Java/JavaVirtualMachines/temurin-21.jdk/Contents/Home/bin')
for ver,commit in [('1.2','19f6449ff4'),('1.8','ec8e7d8ae4')]:
    short=ver.replace('.','')
    work=root/'artifacts'/short
    for d in ['src','defs','client']: (work/d).mkdir(exist_ok=True,parents=True)
    defs=[]
    for name in ['ConfigurationService','ComponentConfiguration']+(['ConfigurationRevisionService'] if short=='18' else []):
        f=work/'src'/(name+'.java')
        f.write_bytes(sp.check_output(['git','-C',src,'show',commit+':kura/org.eclipse.kura.api/src/main/java/org/eclipse/kura/configuration/'+f.name]))
        defs.append(f)
    cp=os.pathsep.join(map(str,[osgi,api,*annotations]))
    sp.run([jdk/'javac','-proc:none','-cp',cp,'-d',work/'defs',*defs],check=True)
    extra='' if short=='12' else '''
        var rr = ctx.getServiceReference(ConfigurationRevisionService.class);
        var read = ctx.getService(rr).readRevision(pid);
        if (!pid.equals(read.configuration().getPid()) || read.revision().isBlank()) throw new AssertionError();
        if (!provider.equals(rr.getBundle().getSymbolicName())) throw new AssertionError();
        ctx.ungetService(rr);'''
    f=work/'src/Probe.java'
    f.write_text('''package compat.v'''+short+''';
import org.eclipse.kura.configuration.*;
import org.osgi.framework.BundleContext;
public class Probe {
    public static String run(BundleContext ctx, String pid) throws Exception {
        var ref = ctx.getServiceReference(ConfigurationService.class);
        var service = ctx.getService(ref);
        var provider = ref.getBundle().getSymbolicName();
        if (!service.getConfigurableComponentPids().contains(pid) || !pid.equals(service.getComponentConfiguration(pid).getPid())) throw new AssertionError();
'''+extra+'''
        ctx.ungetService(ref);
        return provider;
    }
}
''')
    sp.run([jdk/'javac','-proc:none','-cp',str(work/'defs')+os.pathsep+cp,'-d',work/'client',f],check=True)
    mf=work/'manifest'
    mf.write_text('Manifest-Version: 1.0\nBundle-ManifestVersion: 2\nBundle-SymbolicName: compat.v'+short+'\nImport-Package: org.eclipse.kura.configuration;version="['+ver+',2)",\n org.osgi.framework,org.eclipse.kura\n\n')
    out=root/'artifacts'/('consumer'+short+'.jar')
    sp.run([jdk/'jar','cfm',out,mf,'-C',work/'client','.'],check=True)
    print(ver,commit,sha(out.read_bytes()),flush=True)
