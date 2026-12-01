package testing.yofc.r29;

import java.nio.file.FileAlreadyExistsException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.Map;
import org.eclipse.kura.core.deployment.hook.DeploymentHookOutcomeUncertainException;
import org.eclipse.kura.core.deployment.hook.DeploymentRequestContext;
import org.eclipse.kura.deployment.hook.DeploymentHook;
import org.osgi.framework.BundleActivator;
import org.osgi.framework.BundleContext;
import org.osgi.framework.FrameworkUtil;
import org.osgi.framework.ServiceReference;

public final class FileMoveCheck implements BundleActivator {
    private static final Path WORK = Path.of("/opt/eclipse/kura/data/filemove-r29-probe");
    private static final Path TARGET = Path.of("/opt/eclipse/kura-deployment-files/r29-retained.txt");
    private Thread worker;

    @Override
    public void start(BundleContext context) {
        worker = new Thread(() -> run(context), "yofc-r29-filemove-check");
        worker.setDaemon(true);
        worker.start();
    }

    @Override
    public void stop(BundleContext context) throws InterruptedException {
        worker.interrupt();
        worker.join(2000);
    }

    private static void run(BundleContext context) {
        try {
            DeploymentHook hook = findFileMove(context);
            String provider = FrameworkUtil.getBundle(hook.getClass()).getSymbolicName();
            String witness = "YOFC_R29 FILEMOVE_PROVIDER " + provider + " pid=" + ProcessHandle.current().pid();
            System.out.println(witness);
            if (Files.isDirectory(WORK)) {
                Files.writeString(WORK.resolve("providers.log"), witness + "\n", StandardOpenOption.CREATE,
                        StandardOpenOption.APPEND);
            }
            if (!Files.isRegularFile(WORK.resolve("job"))) {
                return;
            }
            try {
                Files.createFile(WORK.resolve("submitted"));
            } catch (FileAlreadyExistsException alreadySubmitted) {
                return;
            }
            long job = Long.parseLong(Files.readString(WORK.resolve("job")).strip());
            Path source = WORK.resolve("original-download.txt");
            var request = new DeploymentRequestContext(source.toString(), "DOWNLOAD", job);
            try {
                hook.postDownload(request, Map.of("destination", TARGET.toString(), "mode", "MOVE", "overwrite", false));
                Files.writeString(WORK.resolve("result"), "APPLIED " + job + "\n");
            } catch (DeploymentHookOutcomeUncertainException pending) {
                Files.writeString(WORK.resolve("result"), "UNKNOWN " + job + "\n");
                Files.writeString(WORK.resolve("diagnosis"), pending.toString() + "\n" + pending.getCause() + "\n");
                System.out.println("YOFC_R29 FILEMOVE_UNKNOWN " + job);
            }
        } catch (InterruptedException stopped) {
            Thread.currentThread().interrupt();
        } catch (Exception failure) {
            System.err.println("YOFC_R29 FILEMOVE_ERROR " + failure);
            failure.printStackTrace();
        }
    }

    private static DeploymentHook findFileMove(BundleContext context) throws Exception {
        for (int attempts = 0; attempts < 180; attempts++) {
            for (ServiceReference<DeploymentHook> reference : context.getServiceReferences(
                    DeploymentHook.class, "(kura.service.pid=FileMoveHook)")) {
                DeploymentHook hook = context.getService(reference);
                if (hook != null) {
                    return hook;
                }
            }
            Thread.sleep(500);
        }
        throw new IllegalStateException("FileMoveHook service unavailable");
    }
}
