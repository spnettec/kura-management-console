import java.util.*;
import java.nio.file.*;
import java.util.jar.JarFile;
import org.osgi.framework.*;
import org.osgi.framework.launch.FrameworkFactory;
import org.osgi.framework.wiring.BundleWiring;

/** Cold resolve and exercise the bundles actually installed on the gateway. */
public class Check {
    static void require(boolean value, String message) {
        if (!value) throw new AssertionError(message);
    }

    public static void main(String[] args) throws Exception {
        var framework = ServiceLoader.load(FrameworkFactory.class).findFirst().orElseThrow().newFramework(
                Map.of(Constants.FRAMEWORK_STORAGE, args[0]));
        framework.start();
        try {
            var context = framework.getBundleContext();
            var names = new HashMap<String, Bundle>();
            var revisions = new HashMap<String, Path>();
            Path root = Path.of("/opt/eclipse/kura").toRealPath();
            for (String directory : List.of("plugins", "siblings/wires")) {
                Path dir = root.resolve(directory);
                if (!Files.isDirectory(dir)) continue;
                try (var files = Files.walk(dir)) {
                    for (Path jar : files.filter(p -> p.toString().endsWith(".jar")).sorted().toList()) {
                        try (var zip = new JarFile(jar.toFile())) {
                            var manifest = zip.getManifest();
                            if (manifest == null) continue;
                            String name = manifest.getMainAttributes().getValue(Constants.BUNDLE_SYMBOLICNAME);
                            if (name == null) continue;
                            name = name.split(";")[0];
                            if (name.equals("org.eclipse.osgi")) continue;
                            String version = manifest.getMainAttributes().getValue(Constants.BUNDLE_VERSION);
                            Path previous = revisions.putIfAbsent(name + " " + version, jar);
                            if (previous != null) {
                                require(!name.equals("org.eclipse.kura.script.provider") && Files.mismatch(previous,jar) == -1,
                                        "duplicate revision " + name + " " + version);
                                continue;
                            }
                            Bundle bundle = context.installBundle("reference:" + jar.toUri());
                            if (names.put(name,bundle) != null && name.equals("org.eclipse.kura.script.provider"))
                                throw new AssertionError("multiple script providers");
                        }
                    }
                }
            }
            for (String name : List.of("org.eclipse.equinox.cm", "org.eclipse.equinox.event", "org.apache.felix.scr",
                    "org.eclipse.kura.script.provider")) names.get(name).start();
            var provider = names.get("org.eclipse.kura.script.provider");
            require(provider.getLocation().contains("/plugins/4s/"), provider.getLocation());
            var service = context.getServiceReference("org.eclipse.kura.script.validation.ScriptValidationService");
            require(service != null && service.getBundle() == provider, "validation service origin");
            Object validator = context.getService(service);
            var validate = validator.getClass().getMethod("validate",String.class,String.class);
            for (String script : List.of("let x = 42;", "let = (")) {
                Object result = validate.invoke(validator,"js",script);
                boolean valid = (boolean) result.getClass().getMethod("isValid").invoke(result);
                require(valid == script.contains("42"),"validator " + script + " -> " + valid);
            }
            System.out.println("CORE VALIDATION OK " + provider.getLocation());
            var consumer = names.get("org.eclipse.kura.wire.script.tools");
            require((consumer != null) == args[1].equals("wires"), "Wires presence");
            if (consumer != null) {
                consumer.start();
                var wires = consumer.adapt(BundleWiring.class).getRequiredWires("osgi.wiring.package");
                require(wires.stream().anyMatch(w -> "org.eclipse.kura.script.wire".equals(
                        w.getCapability().getAttributes().get("osgi.wiring.package"))
                        && w.getProvider().getBundle() == provider), "script package exporter");
                for (String component : List.of("filter.component.FilterComponent","conditional.component.ConditionalComponent")) {
                    var type = consumer.loadClass("org.eclipse.kura.wire.script.tools." + component);
                    var base = type.getSuperclass();
                    require(FrameworkUtil.getBundle(base) == provider,"engine provider " + base);
                    var instance = type.getConstructor().newInstance();
                    base.getMethod("initEngine").invoke(instance);
                    try {
                        require((boolean) base.getMethod("isEngineInit").invoke(instance), "JS context");
                        base.getMethod("addBinding",String.class,Object.class).invoke(instance,"input",41);
                        base.getMethod("evaluate",String.class).invoke(instance,"input + 1 === 42");
                        Object typed = ((Optional<?>) base.getMethod("getResultAsBoolean").invoke(instance)).orElseThrow();
                        require(Boolean.TRUE.equals(typed.getClass().getMethod("getValue").invoke(typed)),"script result");
                        base.getMethod("addBinding",String.class,Object.class).invoke(instance,"properties",new HashMap<>());
                        base.getMethod("evaluate",String.class).invoke(instance,"var output = [newWireRecord(properties)]");
                        Object records = ((Optional<?>)base.getMethod("getBindingAsWireRecordList",String.class).invoke(instance,"output")).orElseThrow();
                        require(((List<?>)records).size() == 1, "records binding");
                        System.out.println("WIRES EVALUATION OK " + component + " -> " + base.getName());
                    } finally { base.getMethod("closeEngine").invoke(instance); }
                }
            }
        } finally {
            framework.stop();
            framework.waitForStop(15000);
        }
    }
}
