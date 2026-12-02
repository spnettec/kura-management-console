import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Collection;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.ServiceLoader;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;
import java.util.jar.JarFile;
import org.osgi.framework.*;
import org.osgi.framework.launch.*;
import org.osgi.framework.wiring.*;

public class Floor {
    static final String PKG = "osgi.wiring.package", CONFIG = "org.eclipse.kura.configuration";
    static final String API = "org.eclipse.kura.api", PROVIDER = "org.eclipse.kura.core.configuration";
    static final String BRIDGE = "org.eclipse.kura.management.bridge";

    static String exported(BundleRevision revision) {
        return revision.getDeclaredCapabilities(PKG).stream()
                .map(cap -> cap.getAttributes()).filter(a -> CONFIG.equals(a.get(PKG)))
                .map(a -> a.get("version").toString()).findFirst().orElseThrow();
    }
    static void wire(Bundle bundle, Bundle api, String expected) {
        BundleWiring wiring = bundle.adapt(BundleWiring.class);
        if (wiring==null) throw new AssertionError("missing wiring "+bundle);
        var peer = wiring.getRequiredWires(PKG).stream().filter(w -> CONFIG.equals(w.getCapability().getAttributes().get(PKG)))
                .findFirst().orElseThrow();
        var version = exported(peer.getProvider());
        if (!expected.equals(version) || peer.getProvider().getBundle().getBundleId()!=api.getBundleId())
            throw new AssertionError(bundle+" wired to "+peer);
        System.out.println("WIRE "+bundle.getSymbolicName()+" config="+version+" apiId="+api.getBundleId());
    }
    static void verify(FrameworkWiring framework, Map<String,Bundle> bundles, String version) {
        Bundle api=bundles.get(API);
        String actual=exported(api.adapt(BundleRevision.class));
        if (!actual.equals(version)) throw new AssertionError("installed export "+actual);
        var current = api.adapt(BundleRevision.class).getDeclaredCapabilities(PKG).stream()
                .filter(c -> CONFIG.equals(c.getAttributes().get(PKG))).findFirst().orElseThrow();
        boolean allow=version.equals("1.9.0");
        for (String name : List.of(PROVIDER,BRIDGE)) {
            Bundle consumer=bundles.get(name);
            var req=consumer.adapt(BundleRevision.class).getDeclaredRequirements(PKG).stream()
                    .filter(r -> r.getDirectives().get("filter").contains("("+PKG+"="+CONFIG+")")).findFirst().orElseThrow();
            boolean matches = req.matches(current);
            boolean resolvable=framework.resolveBundles(List.of(consumer));
            System.out.println("GATE "+name+" "+version+" requirement="+req.getDirectives().get("filter")
                    +" matches="+matches+" resolved="+resolvable);
            if (matches!=allow || resolvable!=allow) throw new AssertionError("gate "+consumer+" "+matches+"/"+resolvable);
            if (allow) {
                wire(consumer,api,version);
            } else {
                try { consumer.start(Bundle.START_TRANSIENT); throw new AssertionError("started under old API"); }
                catch (BundleException rejected) {
                    if (rejected.getType()!=BundleException.RESOLVE_ERROR) throw new AssertionError(rejected);
                }
            }
        }
        for (String name : List.of("compat.v12","compat.v18")) {
            Bundle client=bundles.get(name);
            boolean expected = !version.equals("1.2.0") || name.equals("compat.v12");
            boolean resolved = framework.resolveBundles(List.of(client));
            if (resolved != expected) throw new AssertionError("legacy resolution " + name + " on " + version);
            if (!expected) {
                try { client.start(Bundle.START_TRANSIENT); throw new AssertionError("client started below its floor"); }
                catch (BundleException rejected) {
                    if (rejected.getType() != BundleException.RESOLVE_ERROR) throw new AssertionError(rejected);
                }
                System.out.println("CLIENT REJECTED " + name + " config=" + version);
                continue;
            }
            wire(client,api,version);
        }
    }
    static void refresh(FrameworkWiring framework, Bundle api) throws Exception {
        var events=new LinkedBlockingQueue<FrameworkEvent>();
        framework.refreshBundles(List.of(api),events::add);
        var event=events.poll(30,TimeUnit.SECONDS);
        if (event==null || event.getType()!=FrameworkEvent.PACKAGES_REFRESHED
                || framework.getRemovalPendingBundles().contains(api)) throw new AssertionError("refresh "+event);
    }
    static void update(Bundle api, Path source) throws Exception {
        try (var bytes=Files.newInputStream(source)) { api.update(bytes); }
    }
    static void install(BundleContext ctx, Map<String,Bundle> all, Path jar, boolean api18) throws Exception {
        String name;
        try (var archive=new JarFile(jar.toFile())) {
            name=archive.getManifest().getMainAttributes().getValue(Constants.BUNDLE_SYMBOLICNAME);
        }
        if (name==null) return;
        name=name.split(";")[0];
        if (name.equals("org.eclipse.osgi") || (!api18 && name.equals(API)) || all.containsKey(name)) return;
        Bundle bundle;
        if (api18) {
            try (var in=Files.newInputStream(jar)) { bundle=ctx.installBundle("r149:gateway-api",in); }
        } else {
            bundle=ctx.installBundle("reference:"+jar.toUri());
        }
        all.put(name,bundle);
    }
    static void change(Map<String,Bundle> all, String who, String value, Path countFile) throws Exception {
        var writer=all.get(who);
        long count=(long)writer.loadClass("r149.Raw").getMethod("change",BundleContext.class,String.class)
                .invoke(null,writer.getBundleContext(),value);
        read(all,value,count,true);
        Files.writeString(countFile,Long.toString(count));
    }
    static void read(Map<String,Bundle> all,String value,long count,boolean event) throws Exception {
        var observer=all.get("r149.observer");
        observer.loadClass("r149.Observer").getMethod("check",BundleContext.class,String.class,long.class,boolean.class)
                .invoke(null,observer.getBundleContext(),value,count,event);
    }
    public static void main(String[] args) throws Exception {
        Path b=Path.of(args[0]), storage=Path.of(args[1]), countFile=storage.resolveSibling("count");
        boolean cold=args[2].equals("cold");
        Framework fw=ServiceLoader.load(FrameworkFactory.class).findFirst().orElseThrow()
                .newFramework(Map.of(Constants.FRAMEWORK_STORAGE,storage.toString()));
        fw.start();
        try {
            var ctx=fw.getBundleContext();
            var wiring=fw.adapt(FrameworkWiring.class);
            var all=new HashMap<String,Bundle>();
            for (Bundle installed:ctx.getBundles()) all.put(installed.getSymbolicName(),installed);
            Path old=b.resolve("artifacts/api18.jar");
            Path oldest=b.resolve("artifacts/api12.jar");
            Path newer=b.resolve("current-core/org.eclipse.kura.api-3.0.0-SNAPSHOT.jar");
            if (!cold) {
                install(ctx,all,oldest,true);
                for (String dir:List.of("current-core","agent","clients")) {
                    try (var paths=Files.list(b.resolve(dir))) {
                        for (var p:paths.sorted().toList()) install(ctx,all,p,false);
                    }
                }
            }
            for (String name:List.of("org.eclipse.equinox.cm","r149.writer.a","r149.writer.b","r149.observer"))
                all.get(name).start();
            var observer=all.get("r149.observer");
            observer.loadClass("r149.Observer").getMethod("open",BundleContext.class).invoke(null,observer.getBundleContext());
            Bundle api=all.get(API);
            if (cold) {
                verify(wiring,all,"1.9.0");
                read(all,"beta",Long.parseLong(Files.readString(countFile)),false);
                System.out.println("PASS cold");
                return;
            }
            verify(wiring,all,"1.2.0");
            update(api,old);
            wire(all.get("compat.v12"),api,"1.2.0");
            refresh(wiring,api);
            verify(wiring,all,"1.8.0");
            change(all,"r149.writer.a","alpha",countFile);
            update(api,newer);
            refresh(wiring,api);
            verify(wiring,all,"1.9.0");
            read(all,"alpha",Long.parseLong(Files.readString(countFile)),false);
            change(all,"r149.writer.b","beta",countFile);
            update(api,old);
            // Existing consumers retain their wired revision until the framework refreshes them.
            wire(all.get(PROVIDER),api,"1.9.0");
            wire(all.get(BRIDGE),api,"1.9.0");
            refresh(wiring,api);
            verify(wiring,all,"1.8.0");
            read(all,"beta",Long.parseLong(Files.readString(countFile)),false);
            update(api,oldest);
            refresh(wiring,api);
            verify(wiring,all,"1.2.0");
            read(all,"beta",Long.parseLong(Files.readString(countFile)),false);
            update(api,newer);
            refresh(wiring,api);
            verify(wiring,all,"1.9.0");
            read(all,"beta",Long.parseLong(Files.readString(countFile)),false);
            System.out.println("PASS cycle");
        } finally { fw.stop();fw.waitForStop(15000); }
    }
}
