package test.r66;

import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import org.eclipse.kura.audit.AuditContext;
import org.eclipse.kura.configuration.ConfigurationService;
import org.osgi.framework.*;
import org.osgi.service.event.*;

public class SettledAudit implements BundleActivator {
    private static final Path output = Path.of("/opt/eclipse/kura/data/r66-settled");
    private static final String topic = "org/eclipse/kura/core/configuration/event/CONF_CHANGE_EVENT_TOPIC";
    private Thread worker;

    public void start(BundleContext context) {
        worker = Thread.ofPlatform().name("r66-audit-observer").daemon().start(() -> {
            try {
                while (!Files.exists(output.resolve("run"))) Thread.sleep(250);
                while (context.getBundle(0).getState() != Bundle.ACTIVE) Thread.sleep(250);
                String last = "";
                int stable = 0;
                while (stable < 8) {
                    String cohort = Arrays.stream(context.getBundles()).map(b -> b.getBundleId()+":"+b.getState())
                            .sorted().toList().toString();
                    stable = cohort.equals(last) ? stable+1 : 0;
                    last = cohort;
                    Thread.sleep(500);
                }
                if (Files.exists(output.resolve("dispatch"))) return;
                Files.createFile(output.resolve("dispatch"));
                execute(context);
                Files.createFile(output.resolve("passed"));
            } catch (InterruptedException stopped) {
                Thread.currentThread().interrupt();
            } catch (Throwable error) {
                try (var log = new java.io.PrintWriter(Files.newBufferedWriter(output.resolve("failure")))) {
                    error.printStackTrace(log);
                } catch (Exception ignored) { }
            }
        });
    }

    public void stop(BundleContext context) throws InterruptedException {
        worker.interrupt();
        worker.join(3000);
    }

    private static void execute(BundleContext ctx) throws Exception {
        var cr = Objects.requireNonNull(ctx.getServiceReference(ConfigurationService.class));
        var er = Objects.requireNonNull(ctx.getServiceReference(EventAdmin.class));
        var config = ctx.getService(cr);
        var events = ctx.getService(er);
        var q = new LinkedBlockingQueue<String>();
        String session = UUID.randomUUID().toString();
        String barrier = "test/r66/END";
        var props = new Hashtable<String,Object>();
        props.put(EventConstants.EVENT_TOPIC, new String[]{topic, barrier});
        var listener = ctx.registerService(EventHandler.class, event -> {
            if (session.equals(event.getProperty("session"))) q.add(event.getTopic());
        }, props);
        try (var scope = AuditContext.openScope(new AuditContext(Map.of("session.id", session)));
             var log = new java.io.PrintWriter(Files.newBufferedWriter(output.resolve("receipt")), true)) {
            log.println("pid=" + ProcessHandle.current().pid());
            log.println("provider=" + cr.getBundle().getSymbolicName() + " version=" + cr.getBundle().getVersion());
            log.println("provider-url=" + cr.getBundle().getLocation());
            String pkg = "org.eclipse.kura.configuration";
            var wire = ctx.getBundle().adapt(org.osgi.framework.wiring.BundleWiring.class)
                    .getRequiredWires("osgi.wiring.package").stream()
                    .filter(w -> pkg.equals(w.getCapability().getAttributes().get("osgi.wiring.package")))
                    .findFirst().orElseThrow();
            log.println("api=" + wire.getProvider().getSymbolicName() + " config-export=" + wire.getCapability().getAttributes().get("version"));
            log.println("framework-state=" + ctx.getBundle(0).getState());
            long first = config.snapshot();
            count(events, q, barrier, session, "snapshot-one", log);
            long second = config.snapshot();
            count(events, q, barrier, session, "snapshot-two", log);
            var ids = new TreeSet<>(config.getSnapshots());
            if (ids.last() != second || !Objects.equals(ids.lower(second), first)) throw new AssertionError("snapshot selection changed");
            var caller = Thread.currentThread();
            var sampler = Thread.ofPlatform().daemon().start(() -> {
                try {
                    Thread.sleep(400);
                    try (var writer = new java.io.PrintWriter(Files.newBufferedWriter(output.resolve("trace")))) {
                        var bean = java.lang.management.ManagementFactory.getThreadMXBean();
                        for (var info : bean.dumpAllThreads(false, false)) {
                            if (!(info.getThreadName().startsWith("kura-configuration-provider-") ||
                                    info.getThreadName().equals("main") || info.getThreadId() == caller.threadId() ||
                                    info.getThreadName().contains("metatype"))) continue;
                            writer.println(info.getThreadName()+" "+info.getThreadState()+" owner="+info.getLockOwnerName());
                            for (var frame : info.getStackTrace()) writer.println("  "+frame);
                        }
                    }
                } catch (Exception e) { throw new IllegalStateException(e); }
            });
            long restored;
            try { restored = config.rollback(); } finally { sampler.join(3000); }
            if (restored != first) throw new AssertionError("rollback ID mismatch");
            count(events, q, barrier, session, "rollback", log);
            log.println("rollback-original-id-matched=true");
        } finally {
            listener.unregister();
            ctx.ungetService(er);
            ctx.ungetService(cr);
        }
    }

    private static void count(EventAdmin events, BlockingQueue<String> q, String barrier, String session,
            String phase, java.io.PrintWriter log) throws Exception {
        events.postEvent(new Event(barrier, Map.of("session",session)));
        int count = 0;
        while (true) {
            var next = q.poll(12, TimeUnit.SECONDS);
            if (barrier.equals(next)) break;
            if (!topic.equals(next)) throw new AssertionError("event delivery timeout " + phase);
            count++;
        }
        log.println(phase + "-events=" + count);
        if (count != 1) throw new AssertionError("event count " + phase);
    }
}
