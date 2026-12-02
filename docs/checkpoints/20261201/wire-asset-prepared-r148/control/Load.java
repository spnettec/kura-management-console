import java.lang.reflect.InvocationTargetException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.ServiceLoader;
import java.util.jar.JarFile;
import org.osgi.framework.Bundle;
import org.osgi.framework.Constants;
import org.osgi.framework.BundleContext;
import org.osgi.framework.launch.FrameworkFactory;
import org.osgi.framework.wiring.BundleWiring;

public class Load {
    private static void verifyCoreImports(Bundle bundle, Map<String, String> packages, Path core) throws Exception {
        var remaining = new HashMap<>(packages);
        for (var wire : bundle.adapt(BundleWiring.class).getRequiredWires("osgi.wiring.package")) {
            String pkg = (String) wire.getCapability().getAttributes().get("osgi.wiring.package");
            if (!packages.containsKey(pkg)) continue;
            Bundle provider = wire.getProvider().getBundle();
            String expected = packages.get(pkg);
            String version = wire.getCapability().getAttributes().get("version").toString();
            if (!provider.getSymbolicName().equals(expected) || !provider.getLocation().startsWith("reference:" + core.toUri()))
                throw new AssertionError("unexpected exporter: " + wire);
            if ((pkg.equals("org.eclipse.kura.driver") || pkg.equals("org.eclipse.kura.channel"))
                    && !version.equals("2.0.0")) throw new AssertionError("unexpected API version: " + wire);
            if (remaining.remove(pkg) == null) throw new AssertionError("duplicate package wire: " + pkg);
            System.out.println("IMPORT " + bundle.getSymbolicName() + " " + pkg + " " + version + " " + expected);
        }
        if (!remaining.isEmpty()) throw new AssertionError("unresolved imports " + remaining);
    }

    public static void main(String[] args) throws Exception {
        var framework = ServiceLoader.load(FrameworkFactory.class).findFirst().orElseThrow()
                .newFramework(Map.of(Constants.FRAMEWORK_STORAGE, args[1]));
        framework.start();
        try {
            var context = framework.getBundleContext();
            var names = new HashMap<String, Bundle>();
            var revisions = new HashMap<String, Path>();
            try (var files = Files.walk(Path.of(args[0]))) {
                for (var file : files.filter(p -> p.toString().endsWith(".jar")).sorted().toList()) {
                    try (var jar = new JarFile(file.toFile())) {
                        var manifest = jar.getManifest().getMainAttributes();
                        String name = manifest.getValue(Constants.BUNDLE_SYMBOLICNAME);
                        if (name == null) continue;
                        name = name.split(";")[0];
                        if (name.equals("org.eclipse.osgi")) continue;
                        String key = name + " " + manifest.getValue(Constants.BUNDLE_VERSION);
                        Path other = revisions.putIfAbsent(key, file);
                        if (other != null) {
                            if (Files.mismatch(other, file) != -1) throw new AssertionError("conflicting revision " + key);
                            continue;
                        }
                        Bundle bundle = context.installBundle("reference:" + file.toUri());
                        if (names.putIfAbsent(name, bundle) != null) System.out.println("ADDITIONAL_REVISION " + key);
                    }
                }
            }
            for (String name : List.of("org.eclipse.equinox.cm", "org.apache.felix.scr", "org.eclipse.equinox.event",
                    "org.eclipse.equinox.wireadmin", "org.eclipse.kura.wire.helper.provider",
                    "org.eclipse.kura.wire.component.provider")) {
                Bundle bundle = names.get(name);
                bundle.start();
                System.out.println("START " + name + " " + bundle.getVersion());
            }
            boolean opc = System.getenv("R148_OPC_A_PORT") != null;
            if (opc) names.get("org.eclipse.kura.driver.opcua.provider").start();
            Path core = Path.of(args[0], "core");
            String api = "org.eclipse.kura.api";
            verifyCoreImports(names.get("org.eclipse.kura.wire.component.provider"),
                    Map.of("org.eclipse.kura.asset.provider", "org.eclipse.kura.asset.provider",
                            "org.eclipse.kura.channel",api,"org.eclipse.kura.driver",api,"org.eclipse.kura.wire",api),core);
            verifyCoreImports(names.get("org.eclipse.kura.wire.helper.provider"), Map.of("org.eclipse.kura.wire",api),core);
            if (opc) verifyCoreImports(names.get("org.eclipse.kura.driver.opcua.provider"),
                    Map.of("org.eclipse.kura.channel",api,"org.eclipse.kura.driver",api),core);
            Bundle probe = context.installBundle("reference:" + Path.of(args[2]).toUri());
            probe.start();
            try {
                probe.loadClass("r148.Probe").getMethod("run", BundleContext.class).invoke(null, probe.getBundleContext());
                if (opc) probe.loadClass("r148.OpcWire").getMethod("run", BundleContext.class).invoke(null, probe.getBundleContext());
            } catch (InvocationTargetException e) {
                throw new AssertionError(e.getCause());
            }
        } finally {
            framework.stop();
            framework.waitForStop(10000);
        }
    }
}
