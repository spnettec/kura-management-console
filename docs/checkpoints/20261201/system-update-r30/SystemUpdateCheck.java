package testing.yofc.r30;

import java.io.IOException;
import java.nio.file.FileAlreadyExistsException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import org.eclipse.kura.core.deployment.download.SystemUpdatePublication;
import org.osgi.framework.BundleActivator;
import org.osgi.framework.BundleContext;

public final class SystemUpdateCheck implements BundleActivator {
    private static final Path WORK = Path.of("/opt/eclipse/kura/data/system-update-r30");
    private static final String FILENAME = "update-r30-1.0.sh";
    private static final List<String> STAGES = List.of("publish", "unapproved", "early-verifier", "update",
            "verify", "duplicate");
    private Thread worker;

    @Override
    public void start(BundleContext context) {
        worker = new Thread(SystemUpdateCheck::observe, "yofc-r30-system-update");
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
            Files.writeString(work.resolve("main.pid"), ProcessHandle.current().pid() + "\n");
            for (;;) {
                for (String stage : STAGES) {
                    if (Files.isRegularFile(work.resolve(stage + ".request"))) {
                        dispatch(work, job, stage);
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

    private static void dispatch(Path work, long job, String stage) throws IOException {
        try {
            Files.createFile(work.resolve(stage + ".submitted"));
        } catch (FileAlreadyExistsException alreadySubmitted) {
            return;
        }
        Path script = work.resolve("downloads").resolve(FILENAME);
        Path verification = work.resolve("verification");
        Path verifier = verification.resolve(FILENAME + SystemUpdatePublication.VERIFIER_SUFFIX);
        String result;
        try (var publication = SystemUpdatePublication.open(verification, FILENAME)) {
            switch (stage) {
            case "publish" -> publication.publish(script, work.resolve("staged-update.sh"), verifier,
                    work.resolve("staged-verifier.sh"), job);
            case "early-verifier", "verify" -> publication.admitVerification().runVerifier();
            case "unapproved", "update", "duplicate" -> {
                var execution = publication.admitExecution(script, job);
                execution.requireUnclaimedUpdate();
                execution.runUpdate();
            }
            default -> throw new IllegalArgumentException("Unexpected test phase");
            }
            result = "OK " + stage;
        } catch (IOException refused) {
            result = "REFUSED " + stage + " " + refused;
        }
        Files.writeString(work.resolve(stage + ".result"), result + "\n");
        System.out.println("YOFC_R30 " + result);
    }
}
