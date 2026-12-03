package test.r210;

import java.io.PrintWriter;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.time.Duration;
import java.util.Arrays;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import org.eclipse.kura.configuration.ConfigurationService;
import org.eclipse.kura.type.TypedValue;
import org.eclipse.kura.type.TypedValues;
import org.eclipse.kura.wire.WireComponent;
import org.eclipse.kura.wire.WireEnvelope;
import org.eclipse.kura.wire.WireReceiver;
import org.eclipse.kura.wire.WireRecord;
import org.osgi.framework.Bundle;
import org.osgi.framework.BundleActivator;
import org.osgi.framework.BundleContext;
import org.osgi.framework.FrameworkUtil;
import org.osgi.framework.ServiceReference;
import org.osgi.framework.wiring.BundleWiring;

public final class ScriptObserver implements BundleActivator {
    private static final Path DATA = Path.of("/opt/eclipse/kura/data/r210-observer");
    private static final String WIRES = "org.eclipse.kura.wire.script.tools";
    private static final String ENGINE = "org.eclipse.kura.script.provider";
    private static final String ENGINE_PACKAGE = "org.eclipse.kura.script.wire";
    private static final String VALIDATOR = "org.eclipse.kura.script.validation.ScriptValidationService";
    private static final Fixture FILTER = new Fixture(WIRES + ".FilterComponent", "r210-script-filter", "script",
            "var output = [newWireRecord({READING:newIntegerValue(input.getRecords()[0].getProperties().READING.getValue()+1)})];");
    private static final Fixture CONDITIONAL = new Fixture(WIRES + ".ConditionalComponent",
            "r210-script-conditional", "condition", "input.getRecords()[0].getProperties().READING.getValue()===42");
    private record Fixture(String factory, String pid, String key, String script) { }
    private Thread worker;

    @Override
    public void start(BundleContext ctx) {
        worker = Thread.ofPlatform().daemon().name("r210-script-observer").start(() -> {
            try {
                Path request = DATA.resolve("run");
                while (!Files.isRegularFile(request) || ctx.getBundle(0).getState() != Bundle.ACTIVE) {
                    Thread.sleep(250);
                }
                String[] command = Files.readString(request).strip().split(" ");
                String phase = command[0];
                long process = ProcessHandle.current().pid();
                if (command.length != 2 || !command[1].equals(Long.toString(process))) return;
                if (!List.of("qualified", "absent", "restored").contains(phase)) throw new AssertionError("phase");
                Files.createFile(DATA.resolve(phase + ".dispatch"));
                try (var log = new PrintWriter(Files.newBufferedWriter(DATA.resolve(phase + ".receipt")), true)) {
                    log.println("phase=" + phase + " java.main=" + process);
                    exercise(ctx, phase, log);
                }
                Files.createFile(DATA.resolve(phase + ".passed"));
            } catch (InterruptedException stopped) {
                Thread.currentThread().interrupt();
            } catch (Throwable failure) {
                try (var log = new PrintWriter(Files.newBufferedWriter(DATA.resolve("failure")))) {
                    failure.printStackTrace(log);
                } catch (Exception ignored) {
                    System.err.println(failure);
                }
            }
        });
    }

    @Override
    public void stop(BundleContext ctx) throws InterruptedException {
        worker.interrupt();
        worker.join(Duration.ofSeconds(3));
    }

    private static void exercise(BundleContext ctx, String phase, PrintWriter log) throws Exception {
        boolean installed = !phase.equals("absent");
        ServiceReference<ConfigurationService> cfgRef = await(ctx, ConfigurationService.class, null);
        ConfigurationService cfg = Objects.requireNonNull(ctx.getService(cfgRef));
        Bundle provider = bundle(ctx, ENGINE).orElseThrow();
        require(provider.getState() == Bundle.ACTIVE && provider.getLocation().contains("/plugins/4s/"), "Core provider");
        verifyValidator(ctx, provider, log);
        Optional<Bundle> consumer = bundle(ctx, WIRES);
        require(consumer.isPresent() == installed, "Wires bundle presence");
        var snapshotFile = DATA.resolve("snapshot-id-qualified");
        if (phase.equals("qualified")) {
            require(Files.isRegularFile(DATA.resolve("seed.dispatch")), "original seed");
            require(!Files.exists(snapshotFile), "one snapshot");
            for (Fixture fixture : List.of(FILTER, CONDITIONAL)) {
                var config = cfg.getComponentConfiguration(fixture.pid());
                require(fixture.script().equals(config.getConfigurationProperties().get(fixture.key())),
                        "original live script " + fixture.pid());
            }
            var conditionalConfig = cfg.getComponentConfiguration(CONDITIONAL.pid());
            var props = new HashMap<>(conditionalConfig.getConfigurationProperties());
            require(!Objects.equals(props.get("emitter.port.count"), 2), "original fixture was incomplete");
            props.put("receiver.port.count", 1);
            props.put("emitter.port.count", 2);
            cfg.updateConfiguration(CONDITIONAL.pid(), props, false);
            log.println("confirmed fixture contribution emitter.port.count=2 for original PID");
            Files.writeString(snapshotFile, Long.toString(cfg.snapshot()) + "\n");
        }
        long snapshotId = Long.parseLong(Files.readString(snapshotFile).strip());
        var snapshot = cfg.getSnapshot(snapshotId);
        log.println("snapshot=" + snapshotId + " provider=" + cfgRef.getBundle().getSymbolicName());
        for (Fixture fixture : List.of(FILTER, CONDITIONAL)) {
            var saved = snapshot.stream().filter(c -> c.getPid().equals(fixture.pid())).findFirst().orElseThrow();
            require(fixture.script().equals(saved.getConfigurationProperties().get(fixture.key())),
                    "saved script " + fixture.pid());
            log.println("saved=" + fixture.pid() + " script-sha256=" + digest(fixture.script().getBytes(java.nio.charset.StandardCharsets.UTF_8)));
            if (installed) {
                var active = cfg.getComponentConfiguration(fixture.pid());
                require(fixture.script().equals(active.getConfigurationProperties().get(fixture.key())),
                        "active script " + fixture.pid());
                verifyRuntime(ctx, provider, consumer.orElseThrow(), fixture, log);
            } else {
                require(ctx.getServiceReferences(WireComponent.class, filter(fixture.pid())).isEmpty(),
                        "Wires service still visible " + fixture.pid());
                log.println("receiver-absent=" + fixture.pid());
            }
        }
        ctx.ungetService(cfgRef);
    }

    private static void verifyValidator(BundleContext ctx, Bundle provider, PrintWriter log) throws Exception {
        ServiceReference<?> ref = Objects.requireNonNull(ctx.getServiceReference(VALIDATOR));
        require(ref.getBundle() == provider, "validator ownership");
        Object instance = Objects.requireNonNull(ctx.getService(ref));
        var validate = instance.getClass().getMethod("validate", String.class, String.class);
        for (boolean expected : List.of(true, false)) {
            var result = validate.invoke(instance, "js", expected ? "let r210=42;" : "let = (");
            require(expected == (boolean) result.getClass().getMethod("isValid").invoke(result), "JS validation");
        }
        log.println("validator=accept-valid/reject-invalid location=" + provider.getLocation());
        ctx.ungetService(ref);
    }

    private static void verifyRuntime(BundleContext ctx, Bundle provider, Bundle consumer, Fixture fixture,
            PrintWriter log) throws Exception {
        var ref = await(ctx, WireComponent.class, fixture.pid());
        require(ref.getBundle() == consumer && consumer.getState() == Bundle.ACTIVE, "real DS receiver");
        var receiver = (WireReceiver) Objects.requireNonNull(ctx.getService(ref), "activated receiver " + fixture.pid());
        Class<?> engine = receiver.getClass().getSuperclass();
        require(FrameworkUtil.getBundle(engine) == provider && engine.getName().equals(ENGINE_PACKAGE + ".WireScriptEngine"),
                "class owner");
        var scriptWire = consumer.adapt(BundleWiring.class).getRequiredWires("osgi.wiring.package").stream()
                .filter(wire -> ENGINE_PACKAGE.equals(wire.getCapability().getAttributes().get("osgi.wiring.package")))
                .findFirst().orElseThrow();
        require(scriptWire.getProvider().getBundle() == provider, "OSGi script engine exporter");
        log.println("receiver=" + fixture.pid() + " location=" + consumer.getLocation()
                + " component-class=" + receiver.getClass().getName() + " sha256=" + classHash(receiver.getClass())
                + " engine-class=" + engine.getName() + " sha256=" + classHash(engine)
                + " wire-version=" + scriptWire.getCapability().getAttributes().get("version"));
        if (fixture.equals(FILTER)) {
            call(receiver, 41);
            Optional<?> output = (Optional<?>) engine.getMethod("getBindingAsWireRecordList", String.class)
                    .invoke(receiver, "output");
            List<?> records = (List<?>) output.orElseThrow();
            require(records.size() == 1, "Filter output count");
            TypedValue<?> value = ((WireRecord) records.getFirst()).getProperties().get("READING");
            require(value.getValue().equals(42), "Filter JS result");
            log.println("filter-input=41 output=42");
        } else {
            for (int input : List.of(41, 42)) {
                call(receiver, input);
                Optional<?> result = (Optional<?>) engine.getMethod("getResultAsBoolean").invoke(receiver);
                Object value = ((TypedValue<?>) result.orElseThrow()).getValue();
                require(value.equals(input == 42), "Conditional JS result");
                log.println("conditional-input=" + input + " result=" + value);
            }
        }
        ctx.ungetService(ref);
    }

    private static void call(WireReceiver receiver, int input) {
        receiver.onWireReceive(new WireEnvelope("r210-test-source",
                List.of(new WireRecord(Map.of("READING", TypedValues.newIntegerValue(input))))));
    }

    private static <T> ServiceReference<T> await(BundleContext ctx, Class<T> type, String pid) throws Exception {
        for (int attempt = 0; attempt < 120; attempt++) {
            var refs = ctx.getServiceReferences(type, pid == null ? null : filter(pid));
            if (refs.size() == 1) return refs.iterator().next();
            Thread.sleep(250);
        }
        throw new AssertionError("service missing or ambiguous: " + type.getName() + " " + pid);
    }

    private static String filter(String pid) {
        return "(kura.service.pid=" + pid + ")";
    }

    private static Optional<Bundle> bundle(BundleContext ctx, String symbolicName) {
        var matches = Arrays.stream(ctx.getBundles()).filter(b -> symbolicName.equals(b.getSymbolicName())).toList();
        require(matches.size() <= 1, "duplicate " + symbolicName);
        return matches.stream().findFirst();
    }

    private static String classHash(Class<?> type) throws Exception {
        try (var stream = type.getResourceAsStream("/" + type.getName().replace('.', '/') + ".class")) {
            return digest(Objects.requireNonNull(stream).readAllBytes());
        }
    }

    private static String digest(byte[] data) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(data));
    }

    private static void require(boolean value, String name) {
        if (!value) throw new AssertionError(name);
    }
}
