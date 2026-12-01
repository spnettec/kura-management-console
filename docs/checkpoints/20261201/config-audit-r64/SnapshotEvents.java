package test.r64;

import java.util.*;
import java.util.concurrent.*;
import org.eclipse.kura.audit.AuditContext;
import org.eclipse.kura.configuration.ConfigurationService;
import org.osgi.framework.*;
import org.osgi.service.event.*;

public class SnapshotEvents {
    public static void run() throws Exception {
        var ctx = FrameworkUtil.getBundle(SnapshotEvents.class).getBundleContext();
        var ref = ctx.getServiceReference(ConfigurationService.class);
        var eventRef = ctx.getServiceReference(EventAdmin.class);
        var config = ctx.getService(ref);
        var events = ctx.getService(eventRef);
        String topic = "org/eclipse/kura/core/configuration/event/CONF_CHANGE_EVENT_TOPIC";
        String barrier = "test/r64/END";
        String session = UUID.randomUUID().toString();
        var queue = new LinkedBlockingQueue<String>();
        var props = new Hashtable<String,Object>();
        props.put(EventConstants.EVENT_TOPIC, new String[]{topic, barrier});
        var handler = ctx.registerService(EventHandler.class, event -> {
            if (session.equals(event.getProperty("session"))) queue.add(event.getTopic());
        }, props);
        try (var scope = AuditContext.openScope(new AuditContext(Map.of("session.id", session)))) {
            long first = config.snapshot();
            long second = config.snapshot();
            if (first == second) throw new AssertionError("distinct snapshots required");
            long restored = config.rollback();
            if (restored != first) throw new AssertionError("selected wrong snapshot");
            events.postEvent(new Event(barrier, Map.of("session",session)));
            int count = 0;
            while (true) {
                String next = queue.poll(5, TimeUnit.SECONDS);
                if (barrier.equals(next)) break;
                if (!topic.equals(next)) throw new AssertionError("event queue timeout");
                count++;
            }
            System.out.println("R64 successful snapshots=2 rollback=1 sessionEvents=" + count);
            if (count != 3) throw new AssertionError("expected one event per successful action");
        } finally {
            handler.unregister();
            ctx.ungetService(ref);
            ctx.ungetService(eventRef);
        }
    }
}
