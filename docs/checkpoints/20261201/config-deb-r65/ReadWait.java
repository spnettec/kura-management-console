package test.r65;

import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import org.eclipse.kura.audit.AuditContext;
import org.eclipse.kura.configuration.ConfigurationService;
import org.osgi.framework.*;
import org.osgi.service.event.*;

public class ReadWait implements BundleActivator {
    private static final Path output = Path.of("/opt/eclipse/kura/data/r65-readwait");
    private static final String topic = "org/eclipse/kura/core/configuration/event/CONF_CHANGE_EVENT_TOPIC";
    private Thread worker;

    public void start(BundleContext context) {
        worker = Thread.ofPlatform().name("r65-audit-observer").daemon().start(() -> {
            try {
                while (!Files.exists(output.resolve("run"))) Thread.sleep(250);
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
        String barrier = "test/r65/END";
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
            long target = config.snapshot();
            count(events, q, barrier, session, "snapshot", log);
            Thread caller = Thread.currentThread();
            var trace = output.resolve("trace.txt");
            Thread sampler = Thread.ofPlatform().daemon().start(() -> {
                try (var writer = new java.io.PrintWriter(Files.newBufferedWriter(trace))) {
                    Thread.sleep(350);
                    var bean = java.lang.management.ManagementFactory.getThreadMXBean();
                    for (var info : bean.dumpAllThreads(false, false)) {
                        boolean provider = info.getThreadName().startsWith("kura-configuration-provider-");
                        if (!provider && info.getThreadId() != caller.threadId()) continue;
                        writer.println(info.getThreadName() + " state=" + info.getThreadState()
                                + " lock=" + info.getLockName() + " owner=" + info.getLockOwnerName());
                        for (var frame : info.getStackTrace()) writer.println("  " + frame);
                    }
                } catch (Exception e) { throw new IllegalStateException(e); }
            });
            boolean rejected = false;
            try {
                config.rollback(target);
            } catch (org.eclipse.kura.configuration.ConfigurationRevisionService.Rejected e) {
                if (e.getReason() != org.eclipse.kura.configuration.ConfigurationRevisionService.Reason.CONFLICT) throw e;
                rejected = true;
            } finally {
                sampler.join(3500);
            }
            events.postEvent(new Event(barrier, Map.of("session",session)));
            int count = 0;
            while (true) {
                String next = q.poll(12, TimeUnit.SECONDS);
                if (barrier.equals(next)) break;
                if (!topic.equals(next)) throw new AssertionError("changed queue");
                count++;
            }
            log.println("explicit-rollback=" + (rejected ? "CONFLICT" : "OK") + " events=" + count);
            if (count != (rejected ? 0 : 1)) throw new AssertionError("invalid event count");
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
