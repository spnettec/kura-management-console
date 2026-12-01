package test.r63;

import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import org.eclipse.kura.configuration.ConfigurationRevisionService;
import org.osgi.framework.*;
import org.osgi.service.cm.*;

public class DirectWriter {
    private static void require(boolean value, String check) {
        if (!value) throw new AssertionError(check);
    }

    private static Hashtable<String,Object> copy(Configuration configuration) {
        var props = configuration.getProperties();
        var copy = new Hashtable<String,Object>();
        if (props != null) for (var key : Collections.list(props.keys())) copy.put(key, props.get(key));
        return copy;
    }

    private static void receive(BlockingQueue<Integer> queue, int expected) throws Exception {
        long deadline = System.nanoTime() + Duration.ofSeconds(5).toNanos();
        while (System.nanoTime() < deadline) {
            if (Objects.equals(expected, queue.poll(100, TimeUnit.MILLISECONDS))) return;
        }
        throw new AssertionError("missing ManagedService update " + expected);
    }

    private static ServiceRegistration<ManagedService> register(BundleContext ctx, String pid, BlockingQueue<Integer> q) {
        var props = new Hashtable<String,Object>();
        props.put(Constants.SERVICE_PID, pid);
        return ctx.registerService(ManagedService.class, values -> {
            if (values != null && values.get("value") instanceof Integer value) q.add(value);
        }, props);
    }

    public static void run(BundleContext ctx, String component) throws Exception {
        var cmRef = ctx.getServiceReference(ConfigurationAdmin.class);
        var revisionRef = ctx.getServiceReference(ConfigurationRevisionService.class);
        try {
            var cm = ctx.getService(cmRef);
            var revisions = ctx.getService(revisionRef);
            var stale = revisions.readRevision(component);
            var config = cm.getConfiguration(component, null);
            var changed = copy(config);
            changed.put("field.test", 63);
            long before = config.getChangeCount();
            config.update(changed);
            long after = config.getChangeCount();
            require(after > before, "CM change count");
            try {
                revisions.updateRevision(component, stale.revision(), Map.of("field.test", 64));
                throw new AssertionError("stale update accepted");
            } catch (ConfigurationRevisionService.Rejected expected) {
                require(expected.getReason() == ConfigurationRevisionService.Reason.CONFLICT, "rejection reason " + expected.getReason());
            }
            require(config.getChangeCount() == after && Objects.equals(63, config.getProperties().get("field.test")), "CM preservation");
            var fresh = revisions.readRevision(component);
            require(!fresh.revision().equals(stale.revision()) && Objects.equals(63, fresh.configuration().getConfigurationProperties().get("field.test")), "fresh read");
            System.out.println("R63 cm=" + cmRef.getBundle().getSymbolicName() + " revision=" + revisionRef.getBundle().getSymbolicName()
                    + " stale=CONFLICT originalValue=63 rejectedWriteDelta=0");
            String pid = "test.r63.managed";
            var retained = cm.getConfiguration(pid, ctx.getBundle().getLocation());
            var q = new LinkedBlockingQueue<Integer>();
            var first = register(ctx, pid, q);
            try {
                retained.update(new Hashtable<>(Map.of("value", 1)));
                receive(q, 1);
            } finally {
                first.unregister();
            }
            long initial = retained.getChangeCount();
            retained.update(new Hashtable<>(Map.of("value", 2)));
            long updated = retained.getChangeCount();
            require(updated > initial, "inactive writer");
            var replacementQueue = new LinkedBlockingQueue<Integer>();
            var replacement = register(ctx, pid, replacementQueue);
            try {
                receive(replacementQueue, 2);
                require(retained.getChangeCount() == updated && !q.contains(2), "retained registration");
            } finally {
                replacement.unregister();
            }
            System.out.println("R63 nonDS=ManagedService first=1 unregister dormantWrite=2 replacementDelivery=2 replayWriteDelta=0");
        } finally {
            ctx.ungetService(revisionRef);
            ctx.ungetService(cmRef);
        }
    }
}
