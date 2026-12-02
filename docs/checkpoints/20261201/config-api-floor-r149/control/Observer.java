package r149;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;
import org.osgi.framework.BundleContext;
import org.osgi.service.cm.ConfigurationAdmin;
import org.osgi.service.cm.ConfigurationEvent;
import org.osgi.service.cm.ConfigurationListener;

public final class Observer {
    private static final String PID = "yofc.r149.unregistered";
    private static final LinkedBlockingQueue<ConfigurationEvent> events = new LinkedBlockingQueue<>();
    public static void open(BundleContext ctx) {
        ctx.registerService(ConfigurationListener.class, event -> {
            if (PID.equals(event.getPid())) events.add(event);
        }, null);
    }
    public static void check(BundleContext ctx, String expected, long count, boolean updated) throws Exception {
        var reference = ctx.getServiceReference(ConfigurationAdmin.class);
        var admin = ctx.getService(reference);
        try {
            if (updated) {
                var event = events.poll(5, TimeUnit.SECONDS);
                if (event == null || event.getType()!=ConfigurationEvent.CM_UPDATED || !event.getReference().equals(reference))
                    throw new AssertionError("missing CM update from selected CM service");
                System.out.println("EVENT " + event.getPid() + " publisher=" + event.getReference().getBundle().getSymbolicName());
            }
            var configs = admin.listConfigurations("(service.pid="+PID+")");
            if (configs==null || configs.length!=1) throw new AssertionError("missing original configuration");
            var data = configs[0];
            if (!expected.equals(data.getProperties().get("sample")) || data.getChangeCount()!=count)
                throw new AssertionError("CM continuity: "+data.getProperties().get("sample")+"/"+data.getChangeCount());
            System.out.println("READ "+expected+" count="+count+" binding="+data.getBundleLocation());
        } finally {
            ctx.ungetService(reference);
        }
    }
}
