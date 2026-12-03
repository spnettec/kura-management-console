package test.r206;

import java.io.PrintWriter;
import java.net.HttpURLConnection;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;
import org.eclipse.kura.configuration.ComponentConfiguration;
import org.eclipse.kura.configuration.ConfigurableComponent;
import org.eclipse.kura.configuration.ConfigurationOperationReceiptService;
import org.eclipse.kura.configuration.ConfigurationRevisionService;
import org.eclipse.kura.configuration.ConfigurationService;
import org.eclipse.kura.configuration.metatype.OCD;
import org.eclipse.kura.container.orchestration.ContainerOrchestrationService;
import org.osgi.framework.BundleActivator;
import org.osgi.framework.BundleContext;
import org.osgi.framework.Constants;
import org.osgi.framework.ServiceReference;
import org.osgi.service.cm.ConfigurationAdmin;
import org.osgi.service.component.runtime.ServiceComponentRuntime;
import org.osgi.service.component.runtime.dto.ComponentConfigurationDTO;

public final class ContainerFactoryProbe implements BundleActivator {
    private static final Path OUTPUT = Path.of("/opt/eclipse/kura/data/r206-factory");
    private static final String FACTORY = "org.eclipse.kura.container.provider.ContainerInstance";
    private static final String ENGINE = "org.eclipse.kura.container.orchestration.provider.ContainerOrchestrationService";
    private Thread worker;

    @Override
    public void start(BundleContext context) {
        worker = Thread.ofPlatform().name("r206-container-factory").daemon().start(() -> {
            while (!Thread.currentThread().isInterrupted()) {
                String phase = "invalid";
                try {
                    Path trigger = OUTPUT.resolve("run");
                    if (!Files.exists(trigger)) {
                        Thread.sleep(100);
                        continue;
                    }
                    String[] input = Files.readString(trigger).strip().split(" ");
                    require(input.length == 7, "invalid trigger length");
                    phase = input[0];
                    require(List.of("configure", "engine", "create", "cold", "update", "remove", "absent").contains(phase), "invalid phase");
                    for (int i : List.of(1, 3, 4, 5)) {
                        require(input[i].startsWith("op-") && UUID.fromString(input[i].substring(3)).toString().equals(input[i].substring(3)), "invalid operation ID");
                    }
                    require(input[2].matches("r206-[a-f0-9]{12}"), "invalid logical PID");
                    require(UUID.fromString(input[6]).toString().equals(input[6]), "invalid business identity");
                    if (Files.exists(OUTPUT.resolve(phase + ".dispatch"))) {
                        Thread.sleep(100);
                        continue;
                    }
                    Files.createFile(OUTPUT.resolve(phase + ".dispatch"));
                    try (var log = new PrintWriter(Files.newBufferedWriter(OUTPUT.resolve(phase + ".receipt")), true)) {
                        exercise(context, log, input);
                    }
                    Files.createFile(OUTPUT.resolve(phase + ".passed"));
                } catch (InterruptedException stopped) {
                    Thread.currentThread().interrupt();
                } catch (Throwable failure) {
                    try (var log = new PrintWriter(Files.newBufferedWriter(OUTPUT.resolve(phase + ".failure")))) {
                        failure.printStackTrace(log);
                    } catch (Exception reporting) {
                        failure.addSuppressed(reporting);
                        failure.printStackTrace();
                    }
                    return;
                }
            }
        });
    }

    @Override
    public void stop(BundleContext context) throws InterruptedException {
        worker.interrupt();
        worker.join(3000);
    }

    private static void exercise(BundleContext context, PrintWriter log, String[] input) throws Exception {
        String phase = input[0], engineOp = input[1], pid = input[2], create = input[3], update = input[4], delete = input[5], business = input[6];
        var ca = service(context, ConfigurationAdmin.class);
        var receipts = service(context, ConfigurationOperationReceiptService.class);
        var revisions = service(context, ConfigurationRevisionService.class);
        var scr = service(context, ServiceComponentRuntime.class);
        var orchestration = service(context, ContainerOrchestrationService.class);
        String filter = "(" + ConfigurationService.KURA_SERVICE_PID + "=" + pid + ")";
        var ui = Arrays.stream(context.getBundles()).filter(bundle -> "org.eclipse.kura.web2".equals(bundle.getSymbolicName())).findFirst().orElseThrow();
        Class<?> entry = ui.loadClass("org.eclipse.kura.web.server.util.GwtComponentServiceInternal");
        log.println("phase=" + phase + " MainPID=" + ProcessHandle.current().pid());
        log.println("engine=" + engineOp + " create=" + create + " update=" + update + " delete=" + delete + " logicalPid=" + pid);
        log.println("gwt=" + ui.getLocation());
        log.println("orchestrationClass=" + orchestration.getClass().getName());
        if (phase.equals("configure")) {
            update(revisions, receipts, engineOp, ENGINE, Map.of("enabled", true, "container.engine.host", "unix:///run/docker.sock", "enforcement.enabled", false));
        }
        require(receipts.getOperationReceipt(engineOp).state() == ConfigurationOperationReceiptService.State.CORE_COMMITTED, "original engine configuration not committed");
        require(!receipts.getOperationReceipt(engineOp).businessHealthVerified(), "configuration receipt asserted engine health");
        log.println("engineReceipt=CORE_COMMITTED");
        var engineRead = revisions.readRevision(ENGINE);
        require(Boolean.TRUE.equals(engineRead.configuration().getConfigurationProperties().get("enabled")), "engine disabled");
        require("unix:///run/docker.sock".equals(engineRead.configuration().getConfigurationProperties().get("container.engine.host")), "wrong engine address");
        var images = orchestration.listImageInstanceDescriptors();
        log.println("actualImageCount=" + images.size());
        require(images.size() == 3, "dedicated engine cannot list the three actual loaded images");
        if (phase.equals("configure") || phase.equals("engine")) {
            require(orchestration.listContainerDescriptors().isEmpty(), "business container exists before creation");
            log.println("actualEngineImagesVerified=true");
            return;
        }
        if (phase.equals("create")) {
            require(none(ca.listConfigurations(filter)), "logical factory PID already exists");
            require(receipts.getOperationReceipt(create).state() == ConfigurationOperationReceiptService.State.NOT_FOUND, "create ID already reserved");
            Map<String, Object> properties = new HashMap<>();
            properties.put("container.enabled", true);
            properties.put("container.image", "yofc-r206-workload");
            properties.put("container.image.tag", "2");
            properties.put("container.env", "R206_ID=" + business + ",R206_VALUE=20601");
            properties.put("container.volume", "r206-business:/data");
            properties.put("container.networkMode", "host");
            properties.put("container.ports.internal", "");
            properties.put("container.ports.external", "");
            properties.put("container.gpus", "");
            properties.put("container.memory", "32m");
            properties.put("container.cpus", Float.valueOf("0.25"));
            properties.put("container.image.download.retries", 1);
            entry.getMethod("createFactoryComponentRecorded", String.class, String.class, String.class, Map.class).invoke(null, create, FACTORY, pid, properties);
        }
        var original = receipts.getOperationReceipt(create);
        require(original.state() == ConfigurationOperationReceiptService.State.CORE_COMMITTED && original.createdFactories().equals(Map.of(pid, FACTORY)), "wrong original creation receipt");
        require(!original.businessHealthVerified(), "configuration receipt asserted business health");
        log.println("createReceipt=CORE_COMMITTED");
        if (phase.equals("update")) {
            update(revisions, receipts, update, pid, Map.of("container.env", "R206_ID=" + business + ",R206_VALUE=20602"));
            log.println("updateReceipt=CORE_COMMITTED");
        }
        if (phase.equals("remove")) {
            String revision = revisions.readRevision(pid).revision();
            require(receipts.getOperationReceipt(delete).state() == ConfigurationOperationReceiptService.State.NOT_FOUND, "delete ID already reserved");
            entry.getMethod("deleteFactoryConfigurationRecorded", String.class, String.class, String.class).invoke(null, delete, pid, revision);
        }
        if (phase.equals("remove") || phase.equals("absent")) {
            for (int attempt = 0; attempt < 200; attempt++) {
                if (none(ca.listConfigurations(filter)) && context.getServiceReferences(ConfigurableComponent.class, filter).isEmpty() && orchestration.listContainerDescriptors().isEmpty()) break;
                Thread.sleep(50);
            }
            require(none(ca.listConfigurations(filter)) && context.getServiceReferences(ConfigurableComponent.class, filter).isEmpty(), "deleted factory remains");
            require(orchestration.listContainerDescriptors().isEmpty(), "deleted business container remains");
            require(receipts.getOperationReceipt(delete).state() == ConfigurationOperationReceiptService.State.CORE_COMMITTED, "original delete not committed");
            require(receipts.getOperationReceipt(update).state() == ConfigurationOperationReceiptService.State.CORE_COMMITTED, "original update not committed");
            log.println("deleteReceipt=CORE_COMMITTED cmAbsent=true providerAbsent=true actualContainerAbsent=true");
            return;
        }
        var cm = only(ca.listConfigurations(filter));
        require(FACTORY.equals(cm.getFactoryPid()), "wrong actual factory");
        long changes = cm.getChangeCount();
        var reference = only(context.getServiceReferences(ConfigurableComponent.class, filter).toArray(ServiceReference<?>[]::new));
        long component = (Long) reference.getProperty("component.id"), service = (Long) reference.getProperty(Constants.SERVICE_ID);
        int before = state(scr, component, service);
        require(before == ComponentConfigurationDTO.SATISFIED || before == ComponentConfigurationDTO.ACTIVE, "delayed provider unavailable");
        var using = reference.getUsingBundles();
        var consumers = using == null ? List.<String>of() : Arrays.stream(using).map(bundle -> bundle.getSymbolicName()).sorted().toList();
        require(!consumers.contains(context.getBundle().getSymbolicName()), "probe already acquired target");
        log.println("beforeState=" + before + " consumers=" + consumers);
        log.println("provider=" + reference.getBundle().getSymbolicName() + " location=" + reference.getBundle().getLocation());
        @SuppressWarnings("unchecked")
        var typed = (ServiceReference<ConfigurableComponent>) reference;
        var instance = Objects.requireNonNull(context.getService(typed));
        try {
            require(state(scr, component, service) == ComponentConfigurationDTO.ACTIVE, "actual consumer failed to activate provider");
            String value = phase.equals("update") ? "20602" : "20601";
            for (int attempt = 0; attempt < 200; attempt++) {
                try {
                    if (http("/").equals(value) && http("/original").equals(business)) break;
                } catch (Exception waiting) {
                    if (attempt == 199) throw waiting;
                }
                Thread.sleep(50);
            }
            require(http("/").equals(value) && http("/original").equals(business), "actual HTTP workload has wrong data");
            var descriptor = only(orchestration.listContainerDescriptors().toArray());
            var type = descriptor.getClass();
            String name = (String) type.getMethod("getContainerName").invoke(descriptor);
            String container = (String) type.getMethod("getContainerId").invoke(descriptor);
            require(name.equals(pid), "wrong real container identity");
            require("Created".equals(instance.getClass().getMethod("getState").invoke(instance)), "provider has not reached Created");
            require(cm.getChangeCount() == changes, "business operation changed CM");
            log.println("afterState=ACTIVE serviceId=" + service + " componentId=" + component);
            log.println("actualContainer=" + container + " name=" + name + " actualHTTP=" + value + " originalBusiness=" + business);
            log.println("cmPid=" + cm.getPid() + " changeCount=" + changes + " businessHealthVerified=true");
            log.println("startHistory=" + http("/start-history").replace('\n', '|'));
        } finally {
            context.ungetService(typed);
        }
    }

    private record Updated(ComponentConfiguration original, Map<String, Object> properties) implements ComponentConfiguration {
        public String getPid() { return original.getPid(); }
        public OCD getDefinition() { return original.getDefinition(); }
        public OCD getLocalizedDefinition(String locale) { return original.getLocalizedDefinition(locale); }
        public Map<String, Object> getConfigurationProperties() { return properties; }
    }

    private static void update(ConfigurationRevisionService revisions, ConfigurationOperationReceiptService receipts, String operation, String pid, Map<String, Object> changes) throws Exception {
        require(receipts.getOperationReceipt(operation).state() == ConfigurationOperationReceiptService.State.NOT_FOUND, "update ID already reserved");
        var read = revisions.readRevision(pid);
        Map<String, Object> properties = new HashMap<>(read.configuration().getConfigurationProperties());
        properties.putAll(changes);
        revisions.applyConfigurationPlanIfUnchanged(operation, List.of(new Updated(read.configuration(), properties)), List.of(), Set.of(), Map.of(pid, read.revision()));
        require(receipts.getOperationReceipt(operation).state() == ConfigurationOperationReceiptService.State.CORE_COMMITTED, "recorded update not committed");
    }

    private static String http(String path) throws Exception {
        var connection = (HttpURLConnection) URI.create("http://127.0.0.1:18086" + path).toURL().openConnection();
        connection.setConnectTimeout(1000);
        connection.setReadTimeout(1000);
        try (var stream = connection.getInputStream()) {
            require(connection.getResponseCode() == 200, "actual workload HTTP not 200");
            return new String(stream.readAllBytes(), StandardCharsets.UTF_8).strip();
        } finally {
            connection.disconnect();
        }
    }

    private static int state(ServiceComponentRuntime runtime, long component, long service) {
        return runtime.getComponentDescriptionDTOs().stream().filter(description -> description.name.equals(FACTORY) && !description.immediate)
                .flatMap(description -> runtime.getComponentConfigurationDTOs(description).stream())
                .filter(dto -> dto.id == component && dto.service != null && dto.service.id == service).findFirst().orElseThrow().state;
    }

    private static <T> T service(BundleContext context, Class<T> type) {
        return Objects.requireNonNull(context.getService(Objects.requireNonNull(context.getServiceReference(type))));
    }

    private static <T> T only(T[] values) {
        require(values != null && values.length == 1, "expected exactly one match");
        return values[0];
    }

    private static boolean none(Object[] values) { return values == null || values.length == 0; }
    private static void require(boolean condition, String message) { if (!condition) throw new AssertionError(message); }
}
