package test.r169;

import java.io.PrintWriter;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.HexFormat;
import java.util.Map;
import java.util.Objects;
import java.util.TreeMap;
import java.util.UUID;
import org.eclipse.kura.configuration.ConfigurationOperationReceiptService;
import org.eclipse.kura.configuration.ConfigurationService;
import org.eclipse.kura.data.DataTransportService;
import org.osgi.framework.BundleActivator;
import org.osgi.framework.BundleContext;
import org.osgi.framework.Constants;
import org.osgi.framework.ServiceReference;
import org.osgi.service.cm.Configuration;
import org.osgi.service.cm.ConfigurationAdmin;
import org.osgi.service.component.runtime.ServiceComponentRuntime;
import org.osgi.service.component.runtime.dto.ComponentConfigurationDTO;

public final class MqttFactoryProbe implements BundleActivator {
    private static final Path OUTPUT = Path.of("/opt/eclipse/kura/data/r169-factory");
    private static final String FACTORY = "org.eclipse.kura.core.data.transport.mqtt.MqttDataTransport";
    private static final String BROKER = "mqtt://127.0.0.1:28169/";
    private static final String PID_KEY = ConfigurationService.KURA_SERVICE_PID;
    private Thread worker;

    @Override
    public void start(BundleContext context) {
        worker = Thread.ofPlatform().name("r169-factory-probe").daemon().start(() -> {
            try {
                Path trigger = OUTPUT.resolve("run");
                while (!Files.exists(trigger)) Thread.sleep(100);
                String[] input = Files.readString(trigger).strip().split(" ");
                require(input.length == 3 && (input[0].equals("create") || input[0].equals("cold")), "bad trigger");
                require(input[1].startsWith("op-") && UUID.fromString(input[1].substring(3)).toString().equals(input[1].substring(3)), "bad original operation ID");
                require(input[2].matches("r169-[a-f0-9]{12}"), "bad private PID");
                String phase = input[0];
                if (Files.exists(OUTPUT.resolve(phase + ".dispatch"))) return;
                Files.createFile(OUTPUT.resolve(phase + ".dispatch"));
                try (var log = new PrintWriter(Files.newBufferedWriter(OUTPUT.resolve(phase + ".receipt")), true)) {
                    exercise(context, log, phase, input[1], input[2]);
                }
                Files.createFile(OUTPUT.resolve(phase + ".passed"));
            } catch (InterruptedException stopped) {
                Thread.currentThread().interrupt();
            } catch (Throwable failure) {
                try (var log = new PrintWriter(Files.newBufferedWriter(OUTPUT.resolve("failure")))) {
                    failure.printStackTrace(log);
                } catch (Exception reporting) {
                    failure.addSuppressed(reporting);
                    failure.printStackTrace();
                }
            }
        });
    }

    @Override
    public void stop(BundleContext context) throws InterruptedException {
        worker.interrupt();
        worker.join(3000);
    }

    private static void exercise(BundleContext ctx, PrintWriter log, String phase, String request, String pid) throws Exception {
        boolean create = phase.equals("create");
        String filter = "(" + PID_KEY + "=" + pid + ")";
        var ca = service(ctx, ConfigurationAdmin.class);
        var scr = service(ctx, ServiceComponentRuntime.class);
        var receipts = service(ctx, ConfigurationOperationReceiptService.class);
        var ui = Arrays.stream(ctx.getBundles()).filter(bundle -> "org.eclipse.kura.web2".equals(bundle.getSymbolicName()))
                .findFirst().orElseThrow();
        log.println("MainPID=" + ProcessHandle.current().pid());
        log.println("gwt=" + ui.getLocation());
        log.println("phase=" + phase + " request=" + request + " pid=" + pid);
        var entry = ui.loadClass("org.eclipse.kura.web.server.util.GwtComponentServiceInternal")
                .getMethod("createFactoryComponentRecorded", String.class, String.class, String.class, Map.class);
        String invalidRequest = Files.readString(OUTPUT.resolve("rejected-request")).strip();
        require(!request.equals(invalidRequest), "independent operation ID required");
        verifyRejectedFactory(ctx, ca, receipts, entry, log, create, invalidRequest, pid + "-invalid");
        if (create) {
            require(ca.listConfigurations(filter) == null, "configuration already exists");
            require(receipts.getOperationReceipt(request).state() == ConfigurationOperationReceiptService.State.NOT_FOUND,
                    "request already reserved");
            entry.invoke(null, request, FACTORY, pid,
                    Map.of("broker-url", BROKER, "client-id", pid, "in-flight.persistence", "memory"));
            log.println("installed GWT recorded server helper returned successfully");
        }
        var receipt = receipts.getOperationReceipt(request);
        require(receipt.state() == ConfigurationOperationReceiptService.State.CORE_COMMITTED, "Core did not commit original request");
        require(receipt.createdFactories().equals(Map.of(pid, FACTORY)), "receipt factory mapping differs");
        require(!receipt.businessHealthVerified(), "configured status claimed provider business success");
        Configuration config = only(ca.listConfigurations(filter));
        require(FACTORY.equals(config.getFactoryPid()), "wrong CM factory");
        require(BROKER.equals(config.getProperties().get("broker-url")), "CM broker differs");
        long count = config.getChangeCount();
        log.println("receipt=CORE_COMMITTED cmPid=" + config.getPid() + " count=" + count);
        var registered = only(ctx.getServiceReferences(DataTransportService.class, filter).toArray(ServiceReference<?>[]::new));
        long serviceId = (Long) registered.getProperty(Constants.SERVICE_ID);
        long componentId = (Long) registered.getProperty("component.id");
        int before = state(scr, componentId, serviceId);
        var using = registered.getUsingBundles();
        var consumers = using == null ? java.util.List.<String>of()
                : Arrays.stream(using).map(bundle -> bundle.getSymbolicName()).sorted().toList();
        require(before == ComponentConfigurationDTO.SATISFIED || before == ComponentConfigurationDTO.ACTIVE,
                "service is unavailable before explicit getService, state=" + before);
        require(!consumers.contains(ctx.getBundle().getSymbolicName()), "test already acquired the transport");
        require(before != ComponentConfigurationDTO.ACTIVE || consumers.contains("org.eclipse.kura.core"),
                "already active without the expected product consumer: " + consumers);
        log.println("before=" + (before == ComponentConfigurationDTO.ACTIVE ? "ACTIVE" : "SATISFIED")
                + " componentId=" + componentId + " serviceId=" + serviceId + " consumers=" + consumers);
        log.println("provider=" + registered.getBundle().getSymbolicName() + " location=" + registered.getBundle().getLocation());
        @SuppressWarnings("unchecked")
        var typed = (ServiceReference<DataTransportService>) registered;
        var transport = Objects.requireNonNull(ctx.getService(typed));
        try {
            require(state(scr, componentId, serviceId) == ComponentConfigurationDTO.ACTIVE, "first consumer did not activate original service");
            require(!transport.isConnected(), "unexpected connection before explicit first use");
            log.println("after=ACTIVE componentId=" + componentId + " serviceId=" + serviceId);
            transport.connect();
            require(transport.isConnected(), "did not connect to test broker");
            var token = transport.publish("r169/factory/" + phase, (request + ":" + phase).getBytes(StandardCharsets.UTF_8), 1, false);
            require(token != null, "missing transport token");
            require(config.getChangeCount() == count, "first consumer changed the original CM record");
            require(config.getPid().equals(only(ca.listConfigurations(filter)).getPid()), "CM instance replaced");
            log.println("published=qos1 topic=r169/factory/" + phase + " countUnchanged=" + count);
        } finally {
            transport.disconnect(4000);
            ctx.ungetService(typed);
        }
    }

    private static void verifyRejectedFactory(BundleContext ctx, ConfigurationAdmin ca,
            ConfigurationOperationReceiptService receipts, Method entry, PrintWriter log,
            boolean submit, String request, String pid) throws Exception {
        String filter = "(" + PID_KEY + "=" + pid + ")";
        require(ca.listConfigurations(filter) == null, "invalid CM configuration already exists");
        var before = snapshots();
        if (submit) {
            require(receipts.getOperationReceipt(request).state() == ConfigurationOperationReceiptService.State.NOT_FOUND,
                    "invalid case already reserved");
            try {
                entry.invoke(null, request, FACTORY, pid,
                        Map.of("broker-url", BROKER, "client-id", pid, "in-flight.persistence", false));
                throw new AssertionError("wrong typed input was accepted");
            } catch (InvocationTargetException failure) {
                Throwable cause = failure.getCause();
                require(cause.getClass().getName().equals("org.eclipse.kura.web.shared.GwtKuraException"),
                        "unexpected GWT failure " + cause.getClass().getName());
                require("ILLEGAL_ARGUMENT".equals(cause.getClass().getMethod("getCode").invoke(cause).toString()),
                        "wrong GWT rejection reason");
            }
        }
        var receipt = receipts.getOperationReceipt(request);
        require(receipt.state() == ConfigurationOperationReceiptService.State.REJECTED, "wrong receipt state");
        require("INVALID_ARGUMENT".equals(receipt.rejection()), "wrong receipt rejection reason");
        require(ca.listConfigurations(filter) == null, "invalid configuration reached CM");
        require(ctx.getAllServiceReferences(null, filter) == null, "invalid configuration registered a service");
        require(before.equals(snapshots()), "invalid configuration changed the snapshots");
        log.println("negative request=" + request + " pid=" + pid
                + " receipt=REJECTED reason=INVALID_ARGUMENT cm=absent service=absent snapshots=unchanged count="
                + before.size() + " submitted=" + submit);
    }

    private static Map<String, String> snapshots() throws Exception {
        var observed = new TreeMap<String, String>();
        var sha = MessageDigest.getInstance("SHA-256");
        try (var entries = Files.list(Path.of("/opt/eclipse/kura/user/snapshots"))) {
            for (Path path : entries.filter(file -> file.getFileName().toString().matches("snapshot_[0-9]+\\.xml")).toList()) {
                observed.put(path.getFileName().toString(), HexFormat.of().formatHex(sha.digest(Files.readAllBytes(path))));
            }
        }
        return observed;
    }

    private static <T> T service(BundleContext ctx, Class<T> type) {
        return Objects.requireNonNull(ctx.getService(Objects.requireNonNull(ctx.getServiceReference(type))));
    }

    private static <T> T only(T[] values) {
        require(values != null && values.length == 1, "expected exactly one match");
        return values[0];
    }

    private static int state(ServiceComponentRuntime runtime, long component, long service) {
        return runtime.getComponentDescriptionDTOs().stream()
                .filter(description -> description.name.equals(FACTORY) && !description.immediate)
                .flatMap(description -> runtime.getComponentConfigurationDTOs(description).stream())
                .filter(dto -> dto.id == component && dto.service != null && dto.service.id == service)
                .findFirst().orElseThrow().state;
    }

    private static void require(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }
}
