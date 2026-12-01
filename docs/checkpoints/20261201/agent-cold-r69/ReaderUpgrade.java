package test.r69;

import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import org.eclipse.kura.audit.AuditContext;
import org.eclipse.kura.configuration.ConfigurationService;
import org.osgi.framework.*;
import org.osgi.service.event.*;

public class ReaderUpgrade implements BundleActivator {
    private static final Path output = Path.of("/opt/eclipse/kura/data/r69-settled");
    private static final String topic = "org/eclipse/kura/core/configuration/event/CONF_CHANGE_EVENT_TOPIC";
    private Thread worker;

    public void start(BundleContext context) {
        worker = Thread.ofPlatform().name("r69-audit-observer").daemon().start(() -> {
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
                String phase = Files.readString(output.resolve("run")).strip();
                if (!Set.of("seed", "restore").contains(phase)) throw new AssertionError("phase");
                if (Files.exists(output.resolve(phase + ".dispatch"))) return;
                Files.createFile(output.resolve(phase + ".dispatch"));
                execute(context, phase);
                Files.createFile(output.resolve(phase + ".passed"));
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

    private static void execute(BundleContext ctx, String phase) throws Exception {
        var cr = Objects.requireNonNull(ctx.getServiceReference(ConfigurationService.class));
        var er = Objects.requireNonNull(ctx.getServiceReference(EventAdmin.class));
        var config = ctx.getService(cr);
        var events = ctx.getService(er);
        var q = new LinkedBlockingQueue<String>();
        String session = UUID.randomUUID().toString();
        String barrier = "test/r69/END";
        var props = new Hashtable<String,Object>();
        props.put(EventConstants.EVENT_TOPIC, new String[]{topic, barrier});
        var listener = ctx.registerService(EventHandler.class, event -> {
            if (session.equals(event.getProperty("session"))) q.add(event.getTopic());
        }, props);
        String pid = "r69_wire_logger";
        if (phase.equals("seed")) {
            config.createFactoryConfiguration("org.eclipse.kura.wire.Logger", pid,
                    new HashMap<>(Map.of("log.verbosity", "QUIET")), false);
            awaitValue(ctx, config, pid, "QUIET");
        } else {
            awaitValue(ctx, config, pid, "VERBOSE");
        }
        try (var scope = AuditContext.openScope(new AuditContext(Map.of("session.id", session)));
             var log = new java.io.PrintWriter(Files.newBufferedWriter(output.resolve(phase + ".receipt")), true)) {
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
            var remoteRef = Objects.requireNonNull(ctx.getServiceReference(org.eclipse.kura.management.RemoteManagementService.class));
            try {
                var state = ctx.getService(remoteRef).getStatus();
                String revision = UUID.fromString(state.get("revision")).toString();
                if (!"false".equals(state.get("enabled")) || !"false".equals(state.get("bound"))) throw new AssertionError("remote state");
                log.println("bridge=" + remoteRef.getBundle().getSymbolicName() + " enabled=false bound=false revision=" + revision);
                Path savedRevision = output.resolve("remote-revision");
                if (phase.equals("seed")) Files.writeString(savedRevision, revision, StandardOpenOption.CREATE_NEW);
                else if (!revision.equals(Files.readString(savedRevision))) throw new AssertionError("remote revision changed");
            } finally {
                ctx.ungetService(remoteRef);
            }
            Path original = output.resolve("snapshot-id");
            if (phase.equals("seed")) {
                long id = config.snapshot();
                count(events, q, barrier, session, "seed-snapshot", log);
                Files.writeString(original, Long.toString(id), StandardOpenOption.CREATE_NEW);
            }
            long id = Long.parseLong(Files.readString(original));
            var saved = config.getSnapshot(id);
            var savedLogger = saved.stream().filter(c -> pid.equals(c.getPid())).findFirst().orElseThrow();
            if (!"QUIET".equals(savedLogger.getConfigurationProperties().get("log.verbosity"))) throw new AssertionError("stored Logger value");
            log.println("savedLogger=QUIET");
            var pids = saved.stream().map(c -> c.getPid()).sorted().toList();
            if (pids.isEmpty()) throw new AssertionError("empty snapshot");
            String digest = HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256")
                    .digest(String.join("\n",pids).getBytes(java.nio.charset.StandardCharsets.UTF_8)));
            log.println("snapshot-id=" + id + " components=" + pids.size() + " pid-list-sha256=" + digest);
            Path expected = output.resolve("snapshot-pid-digest");
            if (phase.equals("seed")) {
                Files.writeString(expected,digest,StandardOpenOption.CREATE_NEW);
                var next = new HashMap<>(config.getComponentConfiguration(pid).getConfigurationProperties());
                next.put("log.verbosity", "VERBOSE");
                config.updateConfiguration(pid, next, true);
                log.println("updatedLogger=" + awaitValue(ctx, config, pid, "VERBOSE"));
            } else {
                if (!digest.equals(Files.readString(expected))) throw new AssertionError("cohort mismatch");
                log.println("beforeRollback=" + awaitValue(ctx, config, pid, "VERBOSE"));
                config.rollback(id);
                count(events, q, barrier, session, "original-rollback", log);
                log.println("restoredLogger=" + awaitValue(ctx, config, pid, "QUIET"));
            }
        } finally {
            listener.unregister();
            ctx.ungetService(er);
            ctx.ungetService(cr);
        }
    }

    private static String awaitValue(BundleContext ctx, ConfigurationService config, String pid, String value) throws Exception {
        for (int i = 0; i < 120; i++) {
            var refs = ctx.getAllServiceReferences("org.eclipse.kura.wire.WireComponent", "(kura.service.pid=" + pid + ")");
            if (refs != null && refs.length == 1 && value.equals(refs[0].getProperty("log.verbosity"))
                    && value.equals(config.getComponentConfiguration(pid).getConfigurationProperties().get("log.verbosity"))) {
                return value + " provider=" + refs[0].getBundle().getSymbolicName();
            }
            Thread.sleep(250);
        }
        throw new AssertionError("wire Logger not at " + value);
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
