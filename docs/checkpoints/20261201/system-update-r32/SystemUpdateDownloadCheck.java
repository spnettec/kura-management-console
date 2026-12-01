package testing.yofc.r32;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.lang.reflect.Proxy;
import java.nio.charset.StandardCharsets;
import java.nio.file.FileAlreadyExistsException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.List;
import org.eclipse.kura.cloudconnection.message.KuraMessage;
import org.eclipse.kura.cloudconnection.publisher.CloudNotificationPublisher;
import org.eclipse.kura.core.deployment.CloudDeploymentHandlerV2;
import org.eclipse.kura.core.deployment.download.DeploymentPackageDownloadOptions;
import org.eclipse.kura.core.deployment.install.InstallImpl;
import org.osgi.framework.BundleActivator;
import org.osgi.framework.BundleContext;
import org.osgi.framework.FrameworkUtil;

public final class SystemUpdateDownloadCheck implements BundleActivator {
    private static final Path WORK = Path.of("/opt/eclipse/kura/data/system-update-r32");
    private static final String URL = "http://127.0.0.1:18032/";
    private static final String PUBLISHER = "yofc-r32-original";
    private static final List<String> STAGES = List.of("missing-verifier", "download", "install");
    private Thread worker;

    @Override
    public void start(BundleContext context) {
        worker = new Thread(SystemUpdateDownloadCheck::observe, "yofc-r32-system-update");
        worker.setDaemon(true);
        worker.start();
    }

    @Override
    public void stop(BundleContext context) throws InterruptedException {
        worker.interrupt();
        worker.join(2000);
    }

    private static void observe() {
        try {
            Path work = WORK.toRealPath();
            long job = Long.parseLong(Files.readString(work.resolve("job")).strip());
            var handler = new CloudDeploymentHandlerV2();
            var install = new InstallImpl(handler, work.toString());
            Path verification = Path.of(install.getVerificationDirectory());
            var publisher = localObserver(work, verification, job);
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
            Path verification, CloudNotificationPublisher publisher, String stage) throws IOException {
        try {
            Files.createFile(work.resolve(stage + ".submitted"));
        } catch (FileAlreadyExistsException alreadySubmitted) {
            return;
        }
        boolean missing = stage.equals("missing-verifier");
        var options = new DeploymentPackageDownloadOptions(URL + "update", missing ? "missing-r32" : "update-r32", "1.0");
        options.setSystemUpdate(true);
        options.setInstall(false);
        options.setJobId(missing ? job + 1 : job);
        options.setDownloadProtocol("HTTP");
        options.setBlockSize(1024);
        options.setNotifyBlockSize(1024);
        options.setDownloadDirectory(work.resolve("downloads").toString());
        options.setVerifierURI(URL + (missing ? "missing" : "verify"));
        options.setClientId("yofc-r32-local-target");
        options.setRequestClientId("yofc-r32-local-requester");
        options.setNotificationPublisher(publisher);
        options.setNotificationPublisherPid(PUBLISHER);
        String result;
        try {
            if (stage.equals("install")) {
                install.installSh(options, work.resolve("downloads/update-r32-1.0.sh").toFile());
                install.sendInstallConfirmations("yofc-r32-unrelated", publisher);
                if (Files.exists(work.resolve("verify-witness.txt"))) {
                    throw new IOException("Verifier executed for an unrelated publisher");
                }
                install.sendInstallConfirmations(PUBLISHER, publisher);
                install.sendInstallConfirmations(PUBLISHER, publisher);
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

    private static CloudNotificationPublisher localObserver(Path work, Path verification, long job) {
        return (CloudNotificationPublisher) Proxy.newProxyInstance(CloudNotificationPublisher.class.getClassLoader(),
                new Class<?>[] {CloudNotificationPublisher.class}, (proxy, method, args) -> {
                    if (!method.getName().equals("publish")) {
                        throw new IllegalStateException("Unexpected local publisher call " + method.getName());
                    }
                    var message = (KuraMessage) args[0];
                    var metrics = message.getPayload();
                    Object type = message.getProperties().get("messageType");
                    Object identity = metrics.getMetric("job.id");
                    Object status = metrics.getMetric(type.equals("download") ? "dp.download.status" : "dp.install.status");
                    try {
                        if (Long.valueOf(job).equals(identity) && type.equals("download") && "COMPLETED".equals(status)) {
                            String slot = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256")
                                    .digest("update-r32-1.0.sh".getBytes(StandardCharsets.UTF_8)));
                            Path receipt = verification.resolve(".publication-" + slot + ".properties");
                            if (!Files.readAllLines(receipt).contains("phase=COMMITTED")) {
                                throw new IOException("Completion before durable publication");
                            }
                        }
                        Files.writeString(work.resolve("notices.log"),
                                message.getProperties().get("appId") + " " + type + " " + identity + " "
                                        + status + " " + metrics.getMetric("dp.download.index") + " "
                                        + message.getProperties().get("requestorClientId") + "\n",
                                StandardOpenOption.CREATE, StandardOpenOption.APPEND);
                    } catch (IOException failure) {
                        throw new UncheckedIOException(failure);
                    }
                    return "fixture-observed";
                });
    }
}
