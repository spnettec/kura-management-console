package testing.yofc.r31;

import java.io.IOException;
import java.nio.file.FileAlreadyExistsException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import org.eclipse.kura.core.deployment.download.SystemUpdatePublication;
import org.eclipse.kura.core.deployment.install.DeploymentPackageInstallOptions;
import org.eclipse.kura.core.deployment.install.InstallImpl;
import org.osgi.framework.BundleActivator;
import org.osgi.framework.BundleContext;

public final class SystemUpdatePending implements BundleActivator {
    private static final Path WORK = Path.of("/opt/eclipse/kura/data/system-update-r31");
    private static final String FILENAME = "update-r31-1.0.sh";
    private static final List<String> STAGES = List.of("publish", "dispatch", "guards-before", "guards-after");
    private Thread worker;

    @Override
    public void start(BundleContext context) {
        worker = new Thread(SystemUpdatePending::observe, "yofc-r31-system-update");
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
            var install = new InstallImpl(null, work.toString());
            for (;;) {
                for (String stage : STAGES) {
                    if (Files.isRegularFile(work.resolve(stage + ".request"))) {
                        dispatch(work, job, install, stage);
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

    private static void dispatch(Path work, long job, InstallImpl install, String stage) throws IOException {
        try {
            Files.createFile(work.resolve(stage + ".submitted"));
        } catch (FileAlreadyExistsException alreadySubmitted) {
            return;
        }
        Path script = work.resolve("downloads").resolve(FILENAME);
        Path verification = Path.of(install.getVerificationDirectory());
        Path verifier = verification.resolve(FILENAME + SystemUpdatePublication.VERIFIER_SUFFIX);
        String result;
        try {
            result = switch (stage) {
                case "publish" -> {
                    try (var publication = SystemUpdatePublication.open(verification, FILENAME)) {
                        publication.publish(script, work.resolve("staged-update.sh"), verifier,
                                work.resolve("staged-verifier.sh"), job);
                    }
                    yield "PUBLISHED";
                }
                case "dispatch" -> {
                    var options = new DeploymentPackageInstallOptions("update-r31", "1.0");
                    options.setJobId(job);
                    options.setClientId("yofc-r31-local-fixture");
                    options.setRequestClientId("yofc-r31-test");
                    options.setNotificationPublisherPid("yofc-r31-local-observer");
                    install.installSh(options, script.toFile());
                    yield "UNEXPECTED_SUCCESS";
                }
                case "guards-before", "guards-after" -> observeGuards(install, script, verification, job);
                default -> throw new IllegalArgumentException("Unexpected test phase");
            };
        } catch (InstallImpl.SystemUpdateUncertainException uncertain) {
            result = "UNKNOWN " + uncertain + "\n" + uncertain.getCause();
        } catch (Exception failure) {
            result = "ERROR " + failure;
        }
        Files.writeString(work.resolve(stage + ".result"), result + "\n");
    }

    private static String observeGuards(InstallImpl install, Path script, Path verification, long job)
            throws IOException {
        var out = new StringBuilder();
        refused(out, "original", "already has an original dispatch claim",
                () -> install.checkSystemUpdatePublication(script.toFile(), job));
        try (var publication = SystemUpdatePublication.open(verification, FILENAME)) {
            refused(out, "verifier", "requires the original successful update",
                    () -> publication.admitVerification().runVerifier());
            refused(out, "replacement", "Preserve the original SystemUpdate dispatch",
                    () -> publication.requireNewDownload(script, job + 1));
            refused(out, "retirement", "Preserve the original SystemUpdate dispatch",
                    () -> publication.retire(script));
        }
        return out.toString().stripTrailing();
    }

    private static void refused(StringBuilder out, String action, String expected, CheckedAction operation)
            throws IOException {
        try {
            operation.run();
        } catch (IOException refused) {
            if (refused.getMessage() != null && refused.getMessage().contains(expected)) {
                out.append("REFUSED ").append(action).append(" ").append(refused.getMessage()).append("\n");
                return;
            }
            throw refused;
        }
        throw new IOException("The original unresolved operation was unexpectedly admitted for " + action);
    }

    @FunctionalInterface
    private interface CheckedAction {
        void run() throws IOException;
    }
}
