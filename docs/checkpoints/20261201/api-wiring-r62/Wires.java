import java.nio.file.*;
import java.util.*;
import java.util.jar.*;
import org.osgi.framework.*;
import org.osgi.framework.launch.*;
import org.osgi.framework.wiring.*;

public class Wires {
    private static void position(Bundle consumer) throws Exception {
        var builder = consumer.loadClass("org.eclipse.kura.comm.CommURI$Builder");
        var instance = builder.getConstructor(String.class).newInstance("r62-test-port");
        builder.getMethod("withOpenTimeout", int.class).invoke(instance, 132);
        builder.getMethod("withReceiveTimeout", int.class).invoke(instance, 257);
        var uri = builder.getMethod("build").invoke(instance);
        if (!Integer.valueOf(132).equals(uri.getClass().getMethod("getOpenTimeout").invoke(uri))
                || !Integer.valueOf(257).equals(uri.getClass().getMethod("getReceiveTimeout").invoke(uri))) {
            throw new AssertionError("timeouts changed");
        }
        System.out.println("PROBE position open=132 receive=257");
    }

    private static void channel(Bundle consumer) throws Exception {
        var channel = consumer.loadClass("org.eclipse.kura.channel.Channel");
        var ctor = Arrays.stream(channel.getConstructors()).filter(c -> c.getParameterCount() == 7)
                .findFirst().orElseThrow();
        var params = ctor.getParameterTypes();
        var instance = ctor.newInstance("r62", params[1].getField("READ").get(null),
                params[2].getField("LONG").get(null), params[3].getField("LONG").get(null),
                9007199254740993L, -3L, Map.of());
        if (!Long.valueOf(9007199254740993L).equals(channel.getMethod("getValueScaleAsNumber").invoke(instance))
                || !Long.valueOf(-3L).equals(channel.getMethod("getValueOffsetAsNumber").invoke(instance))) {
            throw new AssertionError("lost integer precision");
        }
        System.out.println("PROBE " + consumer.getSymbolicName() + " scale=9007199254740993 offset=-3");
    }

    public static void main(String[] args) throws Exception {
        var root = Path.of(args[0]).toAbsolutePath();
        var factory = ServiceLoader.load(FrameworkFactory.class).findFirst().orElseThrow();
        var fw = factory.newFramework(Map.of(Constants.FRAMEWORK_STORAGE, args[1]));
        fw.init();
        try {
            var ctx = fw.getBundleContext();
            var targets = new LinkedHashMap<Bundle,Set<String>>();
            var packages = List.of("channel","driver","comm","message").stream().map(v -> "org.eclipse.kura."+v).toList();
            try (var files = Files.list(root)) {
                for (var p : files.sorted().toList()) {
                    try (var jf = new JarFile(p.toFile())) {
                        var attrs = jf.getManifest().getMainAttributes();
                        var bsn = attrs.getValue(Constants.BUNDLE_SYMBOLICNAME);
                        if (bsn == null || bsn.split(";")[0].equals("org.eclipse.osgi")) continue;
                        var b = ctx.installBundle("reference:"+p.toUri());
                        var imports = Objects.toString(attrs.getValue(Constants.IMPORT_PACKAGE), "");
                        var required = new TreeSet<String>();
                        for (var pkg : packages) {
                            if (java.util.regex.Pattern.compile("(?:^|,)\\s*"+java.util.regex.Pattern.quote(pkg)+"(?=;|,|$)").matcher(imports).find()) required.add(pkg);
                        }
                        if (!required.isEmpty()) targets.put(b, required);
                    }
                }
            }
            var resolver = fw.adapt(FrameworkWiring.class);
            var failures = new ArrayList<String>();
            for (var entry : targets.entrySet()) {
                var client = entry.getKey();
                if (!resolver.resolveBundles(List.of(client))) {
                    failures.add(client.getSymbolicName());
                    System.out.println("UNRESOLVED "+client.getSymbolicName());
                    continue;
                }
                var pending = new TreeSet<>(entry.getValue());
                for (var wire : client.adapt(BundleWiring.class).getRequiredWires("osgi.wiring.package")) {
                    var cap = wire.getCapability().getAttributes();
                    var pkg = cap.get("osgi.wiring.package").toString();
                    if (!pending.remove(pkg)) continue;
                    var provider = wire.getProvider().getSymbolicName();
                    var version = cap.get("version").toString();
                    if (!provider.equals("org.eclipse.kura.api") || !version.equals("2.0.0")) throw new AssertionError(wire);
                    System.out.println("WIRE\t"+client.getSymbolicName()+"\t"+pkg+"\t"+provider+"\t"+version);
                }
                if (!pending.isEmpty()) throw new AssertionError(client+" missing "+pending);
            }
            for (var name : List.of("org.eclipse.kura.driver.opcua.provider", "org.eclipse.kura.wire.component.provider",
                    "org.eclipse.kura.linux.position")) {
                var bundle = targets.keySet().stream().filter(b -> name.equals(b.getSymbolicName())).findFirst().orElseThrow();
                if (name.endsWith(".position")) position(bundle);
                else channel(bundle);
            }
            if (targets.isEmpty() || !failures.isEmpty()) throw new AssertionError(failures);
        } finally {
            fw.stop();
            fw.waitForStop(10000);
        }
    }
}
