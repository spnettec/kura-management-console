package test.r209;

import java.io.PrintWriter;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.List;
import java.util.Objects;
import org.eclipse.kura.configuration.ConfigurableComponent;
import org.eclipse.kura.configuration.ConfigurationService;
import org.osgi.framework.BundleActivator;
import org.osgi.framework.BundleContext;
import org.osgi.service.cm.ConfigurationAdmin;
import org.osgi.service.component.runtime.ServiceComponentRuntime;

/** Read-only observation of CM, SCR DTOs and service references; never gets the target service. */
public final class ABObserver implements BundleActivator {
    private static final Path DIRECTORY = Path.of("/opt/eclipse/kura/data/r209-observer");
    private static final String FACTORY = "etherip.driver.ABPlcDriver";
    private Thread worker;

    @Override
    public void start(BundleContext context) {
        worker = Thread.ofPlatform().name("r209-readonly-observer").daemon().start(() -> {
            while (!Thread.currentThread().isInterrupted()) {
                try {
                    Path trigger = DIRECTORY.resolve("run");
                    if (!Files.exists(trigger)) { Thread.sleep(100); continue; }
                    String[] fields = Files.readString(trigger).strip().split(" ");
                    if (fields.length != 2 || !fields[0].matches("[a-z][a-z0-9-]{1,45}") || !fields[1].matches("r209-ab-[a-f0-9]{10}")) throw new IllegalArgumentException("invalid observation identity");
                    String phase = fields[0];
                    if (Files.exists(DIRECTORY.resolve(phase + ".dispatch"))) { Thread.sleep(100); continue; }
                    Files.createFile(DIRECTORY.resolve(phase + ".dispatch"));
                    try (var log = new PrintWriter(Files.newBufferedWriter(DIRECTORY.resolve(phase + ".receipt")), true)) {
                        observe(context, fields[1], log);
                    }
                    Files.createFile(DIRECTORY.resolve(phase + ".passed"));
                } catch (InterruptedException stopped) {
                    Thread.currentThread().interrupt();
                } catch (Throwable failure) {
                    try (var log = new PrintWriter(Files.newBufferedWriter(DIRECTORY.resolve("failure")))) {
                        failure.printStackTrace(log);
                    } catch (Exception reporting) { failure.addSuppressed(reporting); failure.printStackTrace(); }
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

    private static void observe(BundleContext context, String pid, PrintWriter log) throws Exception {
        // These are the only service objects acquired by the observer.
        var cmReference = Objects.requireNonNull(context.getServiceReference(ConfigurationAdmin.class));
        var scrReference = Objects.requireNonNull(context.getServiceReference(ServiceComponentRuntime.class));
        var cm = Objects.requireNonNull(context.getService(cmReference));
        var scr = Objects.requireNonNull(context.getService(scrReference));
        try {
            String filter = "(" + ConfigurationService.KURA_SERVICE_PID + "=" + pid + ")";
            log.println("MainPID=" + ProcessHandle.current().pid() + " logicalPid=" + pid);
            var configurations = cm.listConfigurations(filter);
            log.println("cmCount=" + (configurations == null ? 0 : configurations.length));
            if (configurations != null) {
                for (var configuration : configurations) {
                    if (!FACTORY.equals(configuration.getFactoryPid())) throw new AssertionError("wrong factory owner");
                    log.println("cmPid=" + configuration.getPid() + " changeCount=" + configuration.getChangeCount());
                    for (String name : List.of("hostIp", "port", "slot", "timeout", "readSingle", "writeSingle", "maxRequestItems")) {
                        Object value = configuration.getProperties().get(name);
                        log.println("property=" + name + " type=" + (value == null ? "null" : value.getClass().getName()) + " value=" + value);
                    }
                }
            }
            for (var description : scr.getComponentDescriptionDTOs()) {
                if (!description.name.equals(FACTORY)) continue;
                log.println("descriptionImmediate=" + description.immediate + " providerBundle=" + description.bundle.symbolicName);
                for (var configuration : scr.getComponentConfigurationDTOs(description)) {
                    if (!pid.equals(configuration.properties.get(ConfigurationService.KURA_SERVICE_PID))) continue;
                    log.println("componentId=" + configuration.id + " state=" + configuration.state + " serviceId=" + (configuration.service == null ? "none" : configuration.service.id));
                }
            }
            String assetFilter = "(" + ConfigurationService.KURA_SERVICE_PID + "=" + pid + "-asset)";
            var assets = cm.listConfigurations(assetFilter);
            log.println("assetCmCount=" + (assets == null ? 0 : assets.length));
            if (assets != null) {
                for (var asset : assets) {
                    var props = asset.getProperties();
                    log.println("assetCmPid=" + asset.getPid() + " factory=" + asset.getFactoryPid());
                    var keys = java.util.Collections.list(props.keys()).stream()
                            .filter(k -> k.startsWith("asset.") || k.contains("209#") || k.contains("209."))
                            .sorted().toList();
                    for (String key : keys) log.println("assetProperty=" + key + " value=" + props.get(key));
                }
            }
            var assetRefs = context.getServiceReferences("org.eclipse.kura.asset.Asset", assetFilter);
            log.println("assetReferenceCount=" + (assetRefs == null ? 0 : assetRefs.length));
            var references = context.getServiceReferences(ConfigurableComponent.class, filter);
            log.println("targetReferenceCount=" + references.size());
            for (var reference : references) {
                var using = reference.getUsingBundles();
                var consumers = using == null ? List.<String>of() : Arrays.stream(using).map(bundle -> bundle.getSymbolicName()).sorted().toList();
                if (consumers.contains(context.getBundle().getSymbolicName())) throw new AssertionError("observer acquired target");
                log.println("targetProvider=" + reference.getBundle().getSymbolicName() + " location=" + reference.getBundle().getLocation() + " consumers=" + consumers);
            }
            log.println("targetServiceObjectAcquired=false");
        } finally {
            context.ungetService(cmReference);
            context.ungetService(scrReference);
        }
    }
}
