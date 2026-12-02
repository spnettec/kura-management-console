package r149;
import java.util.Hashtable;
import java.util.Map;
import org.osgi.framework.BundleContext;
import org.osgi.service.cm.ConfigurationAdmin;

public final class Raw {
    static final String PID = "yofc.r149.unregistered";
    public static long change(BundleContext ctx, String value) throws Exception {
        var caller = ctx.getBundle();
        if (caller.getRegisteredServices() != null) throw new AssertionError("writer registered services");
        var reference = ctx.getServiceReference(ConfigurationAdmin.class);
        var admin = ctx.getService(reference);
        try {
            var configuration = admin.getConfiguration(PID, null);
            long before = configuration.getChangeCount();
            configuration.update(new Hashtable<>(Map.of("sample", value)));
            long after = configuration.getChangeCount();
            if (after != before + 1 || !value.equals(configuration.getProperties().get("sample")))
                throw new AssertionError("CM value/count");
            System.out.println("WRITE " + caller.getSymbolicName() + " registeredServices=0 change=" + before
                    + "->" + after + " value=" + value);
            return after;
        } finally {
            ctx.ungetService(reference);
        }
    }
}
