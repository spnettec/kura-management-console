package test.r64;

import java.util.Hashtable;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.*;
import org.eclipse.kura.configuration.ConfigurationOperationReceiptService;
import org.osgi.framework.*;
import org.osgi.service.cm.*;

public class Writer {
    static BundleContext context() { return FrameworkUtil.getBundle(Writer.class).getBundleContext(); }

    public static void write(String pid, int value) throws Exception {
        var ctx = context();
        var ref = ctx.getServiceReference(ConfigurationAdmin.class);
        try {
            ctx.getService(ref).getConfiguration(pid, null).update(new Hashtable<>(Map.of("value", value)));
            System.out.println("R64 writer=" + ctx.getBundle().getSymbolicName() + " value=" + value);
        } finally {
            ctx.ungetService(ref);
        }
    }

    public static void observe(Class<?> otherWriter) throws Exception {
        var ctx = context();
        var cmRef = ctx.getServiceReference(ConfigurationAdmin.class);
        var receiptsRef = ctx.getServiceReference(ConfigurationOperationReceiptService.class);
        String pid = "test.r64." + UUID.randomUUID();
        var events = new LinkedBlockingQueue<ConfigurationEvent>();
        var listener = ctx.registerService(ConfigurationListener.class, event -> {
            if (pid.equals(event.getPid()) && event.getType() == ConfigurationEvent.CM_UPDATED) events.add(event);
        }, null);
        try {
            var cm = ctx.getService(cmRef);
            var receipts = ctx.getService(receiptsRef);
            var config = cm.getConfiguration(pid, null);
            String controlId = "op-" + UUID.randomUUID();
            for (int value : new int[]{1, 2}) {
                long before = config.getChangeCount();
                if (value == 1) write(pid, value);
                else otherWriter.getMethod("write", String.class, int.class).invoke(null, pid, value);
                var event = events.poll(5, TimeUnit.SECONDS);
                if (event == null || !cmRef.equals(event.getReference()) || config.getChangeCount() != before + 1
                        || !Integer.valueOf(value).equals(config.getProperties().get("value"))) throw new AssertionError();
                System.out.println("R64 event=" + event.getReference().getBundle().getSymbolicName()
                        + " type=CM_UPDATED changeCountDelta=1 retainedValue=" + value);
            }
            if (receipts.getOperationReceipt(controlId).state() != ConfigurationOperationReceiptService.State.NOT_FOUND)
                throw new AssertionError("unsubmitted control ID");
            System.out.println("R64 independent unsubmitted Core ID=NOT_FOUND");
        } finally {
            listener.unregister();
            ctx.ungetService(receiptsRef);
            ctx.ungetService(cmRef);
        }
    }
}
