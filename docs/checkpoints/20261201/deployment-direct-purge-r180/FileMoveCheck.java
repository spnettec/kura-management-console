package testing.yofc.r180;

import java.nio.file.FileAlreadyExistsException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.Map;
import org.eclipse.kura.core.deployment.hook.DeploymentRequestContext;
import org.eclipse.kura.deployment.hook.DeploymentHook;
import org.osgi.framework.BundleActivator;
import org.osgi.framework.BundleContext;
import org.osgi.framework.FrameworkUtil;
import org.osgi.framework.ServiceReference;

public final class FileMoveCheck implements BundleActivator {
    private static final Path WORK = Path.of("/opt/eclipse/kura/data/filemove-r180-probe");
    private static final Path TARGET = Path.of("/opt/eclipse/kura-deployment-files/r180-retained.txt");
    private Thread worker;

    @Override
    public void start(BundleContext context) {
        worker = new Thread(() -> run(context), "yofc-r180-filemove-check");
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
            String witness = "YOFC_R180 FILEMOVE_PROVIDER " + provider + " pid=" + ProcessHandle.current().pid();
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
            hook.postDownload(request, Map.of("destination", TARGET.toString(), "mode", "MOVE", "overwrite", false));
            if (Files.exists(source)) {
                throw new IllegalStateException("MOVE did not remove the original source");
            }
            Files.writeString(WORK.resolve("result"), "APPLIED " + job + "\n");
            System.out.println("YOFC_R180 FILEMOVE_APPLIED " + job);
        } catch (InterruptedException stopped) {
            Thread.currentThread().interrupt();
        } catch (Exception failure) {
            System.err.println("YOFC_R180 FILEMOVE_ERROR " + failure);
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
