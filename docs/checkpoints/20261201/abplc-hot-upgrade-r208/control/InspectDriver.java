import java.lang.instrument.Instrumentation;
import java.lang.reflect.Field;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.concurrent.atomic.AtomicReference;

public final class InspectDriver {
    private static final String PID = "r208-ab-ea25d5854d";
    public static void agentmain(String phase, Instrumentation vm) throws Exception {
        if (!phase.matches("[a-z][a-z0-9-]{1,35}")) throw new IllegalArgumentException(phase);
        Path output = Path.of("/opt/eclipse/kura/data/r208-observer/attach-" + phase + ".txt");
        try (var out = Files.newBufferedWriter(output, StandardOpenOption.CREATE_NEW)) {
            out.write("main=" + ProcessHandle.current().pid() + "\n");
            Class<?> base = vm.getAllLoadedClasses().length == 0 ? null :
                    java.util.Arrays.stream(vm.getAllLoadedClasses())
                            .filter(c -> c.getName().equals("org.eclipse.kura.asset.provider.BaseAsset"))
                            .findFirst().orElseThrow();
            ClassLoader loader = base.getClassLoader();
            Class<?> fw = loader.loadClass("org.osgi.framework.FrameworkUtil");
            Class<?> bundle = loader.loadClass("org.osgi.framework.Bundle");
            Class<?> context = loader.loadClass("org.osgi.framework.BundleContext");
            Class<?> ref = loader.loadClass("org.osgi.framework.ServiceReference");
            Object ctx = bundle.getMethod("getBundleContext").invoke(fw.getMethod("getBundle", Class.class).invoke(null, base));
            var refs = context.getMethod("getServiceReferences", String.class, String.class);
            Object[] dr = (Object[]) refs.invoke(ctx,"org.eclipse.kura.driver.Driver","(kura.service.pid="+PID+")");
            Object[] ar = (Object[]) refs.invoke(ctx,"org.eclipse.kura.asset.Asset","(kura.service.pid="+PID+"-asset)");
            if (dr == null || ar == null || dr.length != 1 || ar.length != 1)
                throw new IllegalStateException("Expected one original Driver and Asset reference");
            Object driverRef = dr[0];
            out.write("driver.service.id=" + ref.getMethod("getProperty", String.class).invoke(driverRef, "service.id") + "\n");
            Object[] consumers = (Object[]) ref.getMethod("getUsingBundles").invoke(driverRef);
            for (Object consumer : consumers == null ? new Object[0] : consumers)
                out.write("driver.consumer=" + bundle.getMethod("getSymbolicName").invoke(consumer) + "\n");
            Object asset = context.getMethod("getService", ref).invoke(ctx, ar[0]);
            try {
                Field stateField = base.getDeclaredField("driverState");
                stateField.setAccessible(true);
                Object state = ((AtomicReference<?>) stateField.get(asset)).get();
                Object driver = state.getClass().getMethod("getDriver").invoke(state);
                Object prepared = state.getClass().getMethod("getPreparedRead").invoke(state);
                Field enclosing = prepared.getClass().getDeclaredField("this$0");
                enclosing.setAccessible(true);
                if (enclosing.get(prepared) != driver) throw new IllegalStateException("PreparedRead belongs to another Driver");
                out.write("prepared.enclosingIsAssetDriver=true\n");
                out.write("prepared.sameClassLoader=" + (prepared.getClass().getClassLoader()==driver.getClass().getClassLoader()) + "\n");
                for (Object value : new Object[]{driver, prepared}) {
                    Class<?> cls = value.getClass();
                    Object owner = fw.getMethod("getBundle", Class.class).invoke(null, cls);
                    Object registered = ref.getMethod("getBundle").invoke(driverRef);
                    if (registered != owner) throw new IllegalStateException("Registered and actual Driver bundle differ");
                    var resource = cls.getResource("/" + cls.getName().replace('.', '/') + ".class");
                    try (var stream = resource.openStream()) {
                        out.write("class=" + cls.getName()
                            + " instance=" + System.identityHashCode(value)
                            + " loader=" + System.identityHashCode(cls.getClassLoader())
                            + " version=" + bundle.getMethod("getVersion").invoke(owner)
                            + " bundle=" + bundle.getMethod("getBundleId").invoke(owner)
                            + " location=" + bundle.getMethod("getLocation").invoke(owner)
                            + " resource=" + resource
                            + " sha256=" + HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(stream.readAllBytes())) + "\n");
                    }
                }
            } finally {
                context.getMethod("ungetService", ref).invoke(ctx, ar[0]);
            }
        }
    }
}
