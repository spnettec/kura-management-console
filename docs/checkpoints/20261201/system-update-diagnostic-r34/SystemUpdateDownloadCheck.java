package testing.yofc.r34;

import java.io.IOException;
import java.nio.file.FileAlreadyExistsException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.TimeUnit;
import java.util.function.BooleanSupplier;
import org.eclipse.kura.cloud.CloudService;
import org.eclipse.kura.cloudconnection.CloudConnectionManager;
import org.eclipse.kura.cloudconnection.factory.CloudConnectionFactory;
import org.eclipse.kura.configuration.ConfigurationService;
import org.eclipse.kura.configuration.Password;
import org.eclipse.kura.data.DataTransportService;
import org.eclipse.kura.cloudconnection.publisher.CloudNotificationPublisher;
import org.eclipse.kura.core.deployment.CloudDeploymentHandlerV2;
import org.eclipse.kura.core.deployment.download.DeploymentPackageDownloadOptions;
import org.eclipse.kura.core.deployment.install.InstallImpl;
import org.osgi.framework.BundleActivator;
import org.osgi.framework.BundleContext;
import org.osgi.framework.FrameworkUtil;

public final class SystemUpdateDownloadCheck implements BundleActivator {
    private static final Path WORK = Path.of("/opt/eclipse/kura/data/system-update-r34");
    private static final String URL = "http://127.0.0.1:18034/";
    private static final String CLOUD = "yofc-r34-cloud";
    private static final String BROKER = "tcp://127.0.0.1:18884";
    private static final String GATEWAY = "r34-gateway";
    private static final String ACCOUNT = "r34-account";
    private static final List<String> STAGES = List.of("missing-verifier", "download", "install");
    private Thread worker;

    @Override
    public void start(BundleContext context) {
        worker = new Thread(() -> observe(context), "yofc-r34-system-update");
        worker.setDaemon(true);
        worker.start();
    }

    @Override
    public void stop(BundleContext context) throws InterruptedException {
        worker.interrupt();
        worker.join(2000);
    }

    private static void observe(BundleContext context) {
        try {
            Path work = WORK.toRealPath();
            long job = Long.parseLong(Files.readString(work.resolve("job")).strip());
            var handler = new CloudDeploymentHandlerV2();
            var install = new InstallImpl(handler, work.toString());
            Path verification = Path.of(install.getVerificationDirectory());
            var publisher = configurePublisher(context, work);
            for (;;) {
                for (String stage : STAGES) {
                    if (Files.isRegularFile(work.resolve(stage + ".request"))) {
                        dispatch(work, job, handler, install, verification, publisher, stage);
                    }
                }
                Thread.sleep(200);
            }
        } catch (InterruptedException stopped) {
            Thread.currentThread().interrupt();
        } catch (Exception failure) {
            failure.printStackTrace(System.err);
        }
    }

    private static void dispatch(Path work, long job, CloudDeploymentHandlerV2 handler, InstallImpl install,
            Path verification, Publisher publisher, String stage) throws IOException {
        try {
            Files.createFile(work.resolve(stage + ".submitted"));
        } catch (FileAlreadyExistsException alreadySubmitted) {
            return;
        }
        boolean missing = stage.equals("missing-verifier");
        var options = new DeploymentPackageDownloadOptions(URL + "update", missing ? "missing-r34" : "update-r34", "1.0");
        options.setSystemUpdate(true);
        options.setInstall(false);
        options.setJobId(missing ? job + 1 : job);
        options.setDownloadProtocol("HTTP");
        options.setBlockSize(1024);
        options.setNotifyBlockSize(1024);
        options.setDownloadDirectory(work.resolve("downloads").toString());
        options.setVerifierURI(URL + (missing ? "missing" : "verify"));
        options.setClientId("yofc-r34-local-target");
        options.setRequestClientId("yofc-r34-local-requester");
        options.setNotificationPublisher(publisher.service());
        options.setNotificationPublisherPid(publisher.pid());
        String result;
        try {
            if (stage.equals("install")) {
                install.installSh(options, work.resolve("downloads/update-r34-1.0.sh").toFile());
                install.sendInstallConfirmations("yofc-r34-unrelated", publisher.service());
                if (Files.exists(work.resolve("verify-witness.txt"))) {
                    throw new IOException("Verifier executed for an unrelated publisher");
                }
                install.sendInstallConfirmations(publisher.pid(), publisher.service());
                install.sendInstallConfirmations(publisher.pid(), publisher.service());
            } else {
                var owner = FrameworkUtil.getBundle(CloudDeploymentHandlerV2.class);
                var type = owner.loadClass("org.eclipse.kura.core.deployment.download.impl.DownloadImpl");
                var download = type.getConstructor(DeploymentPackageDownloadOptions.class,
                        CloudDeploymentHandlerV2.class).newInstance(options, handler);
                type.getMethod("setVerificationDirectory", String.class).invoke(download, verification.toString());
                type.getMethod("downloadDeploymentPackageInternal").invoke(download);
            }
            result = "RETURNED " + stage;
        } catch (Exception failure) {
            result = "ERROR " + failure + " " + failure.getCause();
        }
        Files.writeString(work.resolve(stage + ".result"), result + "\n");
    }

    private static Publisher configurePublisher(BundleContext context, Path work) throws Exception {
        var configuration = service(context, ConfigurationService.class, null);
        var factory = service(context, CloudConnectionFactory.class,
                "(service.pid=org.eclipse.kura.core.cloud.factory.DefaultCloudServiceFactory)");
        String db = "org.eclipse.kura.db.H2DbService";
        if (!configuration.getConfigurableComponentPids().contains(db)) {
            configuration.createFactoryConfiguration("org.eclipse.kura.core.db.H2DbService", db,
                    new HashMap<>(Map.of("db.connector.url", "jdbc:h2:file:" + work.resolve("messages"))), false);
        }
        factory.createConfiguration(CLOUD, "R34 notification fixture", "Isolated loopback MQTT");
        var stack = factory.getStackComponentsPids(CLOUD);
        if (stack.size() != 3 || !stack.getFirst().equals(CLOUD)) {
            throw new IOException("Unexpected Kapua stack");
        }
        var cloud = service(context, CloudService.class, pid(CLOUD));
        String pin = Files.readString(work.resolve("broker.pin")).strip();
        configuration.updateConfiguration(stack.get(2), new HashMap<>(Map.of("broker-url", BROKER,
                "username", "r34-fixture", "password", new Password(pin.toCharArray()),
                "client-id", GATEWAY, "topic.context.account-name", ACCOUNT, "timeout", 3)), false);
        configuration.updateConfiguration(CLOUD, new HashMap<>(Map.of("topic.control-prefix", "EDC",
                "payload.encoding", "simple-json", "encode.gzip", false)), false);
        var transport = service(context, DataTransportService.class, pid(stack.get(2)));
        await(() -> BROKER.equals(transport.getBrokerUrl()) && GATEWAY.equals(transport.getClientId())
                && ACCOUNT.equals(transport.getAccountName()), "configured transport");
        var manager = service(context, CloudConnectionManager.class, pid(CLOUD));
        manager.connect();
        await(manager::isConnected, "authenticated loopback MQTT");
        var result = (CloudNotificationPublisher) cloud.getClass().getMethod("getNotificationPublisher").invoke(cloud);
        var original = (String) cloud.getClass().getMethod("getNotificationPublisherPid").invoke(cloud);
        var owner = FrameworkUtil.getBundle(result.getClass()).getSymbolicName();
        if (!owner.equals("org.eclipse.kura.cloudconnection.kapua.mqtt.provider")) {
            throw new IOException("Unexpected notification publisher bundle");
        }
        Files.writeString(work.resolve("mqtt-ready"), owner + "\n" + original + "\n");
        return new Publisher(result, original);
    }

    private static String pid(String value) {
        return "(kura.service.pid=" + value + ")";
    }

    private static <T> T service(BundleContext context, Class<T> type, String filter) throws Exception {
        var deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(35);
        while (System.nanoTime() < deadline) {
            for (var reference : context.getServiceReferences(type, filter)) {
                T service = context.getService(reference);
                if (service != null) {
                    return service;
                }
            }
            Thread.sleep(100);
        }
        throw new IOException("Service unavailable " + type.getName());
    }

    private static void await(BooleanSupplier condition, String stage) throws Exception {
        var deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(35);
        while (!condition.getAsBoolean()) {
            if (System.nanoTime() >= deadline) {
                throw new IOException("Timed out " + stage);
            }
            Thread.sleep(100);
        }
    }

    private record Publisher(CloudNotificationPublisher service, String pid) {}
}
