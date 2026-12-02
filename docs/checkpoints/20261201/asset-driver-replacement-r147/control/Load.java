import java.lang.reflect.InvocationTargetException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.ServiceLoader;
import java.util.jar.JarFile;

import org.osgi.framework.Bundle;
import org.osgi.framework.BundleContext;
import org.osgi.framework.Constants;
import org.osgi.framework.launch.Framework;
import org.osgi.framework.launch.FrameworkFactory;
import org.osgi.framework.wiring.BundleWiring;

public class Load {
    private static void verifyWires(Bundle consumer, Map<String, String> expected) {
        var seen = new HashSet<String>();
        for (var wire : consumer.adapt(BundleWiring.class).getRequiredWires("osgi.wiring.package")) {
            var attributes = wire.getCapability().getAttributes();
            String name = (String) attributes.get("osgi.wiring.package");
            if (!expected.containsKey(name)) continue;
            String version = attributes.get("version").toString();
            Bundle exporter = wire.getProvider().getBundle();
            if (!"org.eclipse.kura.api".equals(exporter.getSymbolicName()) || !expected.get(name).equals(version)
                    || !exporter.getLocation().startsWith("reference:file:")) {
                throw new AssertionError(wire);
            }
            System.out.println("WIRE " + consumer.getSymbolicName() + " " + name + " " + version + " "
                    + exporter.getSymbolicName());
            seen.add(name);
        }
        if (!seen.equals(expected.keySet())) throw new AssertionError("Missing package wires: " + expected);
    }

    private static void run(Bundle actor, String className) throws Exception {
        try {
            actor.loadClass(className).getMethod("run", BundleContext.class).invoke(null, actor.getBundleContext());
        } catch (InvocationTargetException ex) {
            throw new AssertionError(ex.getCause());
        }
    }

    public static void main(String[] args) throws Exception {
        Path payloads = Path.of(args[0]);
        Framework framework = ServiceLoader.load(FrameworkFactory.class).findFirst().orElseThrow()
                .newFramework(Map.of(Constants.FRAMEWORK_STORAGE, args[1], "eclipse.consoleLog", "true"));
        framework.start();
        try {
            BundleContext context = framework.getBundleContext();
            var bundles = new HashMap<String, Bundle>();
            try (var paths = Files.list(payloads)) {
                for (Path file : paths.sorted().toList()) {
                    try (var jar = new JarFile(file.toFile())) {
                        String name = jar.getManifest().getMainAttributes().getValue(Constants.BUNDLE_SYMBOLICNAME);
                        if (name == null || name.split(";")[0].equals("org.eclipse.osgi")) continue;
                        Bundle bundle = context.installBundle("reference:" + file.toUri());
                        bundles.put(bundle.getSymbolicName(), bundle);
                    }
                }
            }
            for (String name : List.of("org.eclipse.equinox.cm","org.apache.felix.scr","org.eclipse.kura.asset.provider")) {
                Bundle target = bundles.get(name);
                target.start();
                System.out.println("START " + name + " " + target.getVersion());
            }
            verifyWires(bundles.get("org.eclipse.kura.asset.provider"),
                    Map.of("org.eclipse.kura.driver","2.0.0","org.eclipse.kura.channel","2.0.0","org.eclipse.kura.asset","1.0.0"));
            boolean opc = System.getenv("R147_OPC_A_PORT") != null;
            if (opc) {
                Bundle provider = bundles.get("org.eclipse.kura.driver.opcua.provider");
                provider.start();
                verifyWires(provider, Map.of("org.eclipse.kura.driver","2.0.0","org.eclipse.kura.channel","2.0.0"));
            }
            Bundle actor = context.installBundle("reference:" + Path.of(args[2]).toUri());
            actor.start();
            if (System.getenv("R147_OPC_ONLY") == null) run(actor, "r147.Probe");
            if (opc) run(actor, "r147.OpcProbe");
        } finally {
            framework.stop();
            framework.waitForStop(10000);
        }
    }
}
