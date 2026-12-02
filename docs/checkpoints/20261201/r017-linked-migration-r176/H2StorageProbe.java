package test.r176;

import java.nio.file.Files;
import java.nio.file.Path;
import java.sql.SQLException;
import org.eclipse.kura.db.H2DbService;
import org.eclipse.kura.configuration.ConfigurationOperationReceiptService;
import org.osgi.framework.BundleActivator;
import org.osgi.framework.BundleContext;
import org.osgi.framework.ServiceReference;

public final class H2StorageProbe implements BundleActivator {
    private static final Path DATA = Path.of("/opt/eclipse/kura/data/r176-h2-evidence");
    private static final String PID = "r176-file-h2";
    private static final String URL = "jdbc:h2:file:/opt/eclipse/kura/data/r176-h2-evidence/storage";
    private static final String FACTORY = "org.eclipse.kura.core.db.H2DbService";
    private Thread worker;

    @Override
    public void start(BundleContext context) {
        worker = Thread.ofPlatform().name("r176-h2-probe").daemon().start(() -> {
            for (String phase : new String[]{"seed", "read"}) {
                try {
                    Path trigger = DATA.resolve(phase + ".request");
                    while (!Files.exists(trigger)) {
                        Thread.sleep(100);
                    }
                    Path dispatched = DATA.resolve(phase + ".dispatched");
                    if (Files.exists(dispatched)) {
                        continue;
                    }
                    Files.createFile(dispatched);
                    String id = Files.readString(trigger).strip();
                    if (!id.matches("op-[a-f0-9-]{36}")) {
                        throw new IllegalArgumentException("Expected the isolated operation ID");
                    }
                    String result = exercise(context, phase.equals("seed"), id);
                    Files.writeString(DATA.resolve(phase + ".passed"), result);
                } catch (InterruptedException stopped) {
                    Thread.currentThread().interrupt();
                    return;
                } catch (Exception failure) {
                    try (var report = new java.io.PrintWriter(Files.newBufferedWriter(DATA.resolve(phase + ".failed")))) {
                        failure.printStackTrace(report);
                    } catch (java.io.IOException ignored) {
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

    private static String exercise(BundleContext context, boolean seed, String id) throws Exception {
        var receipt = waitFor(context, ConfigurationOperationReceiptService.class, null);
        if (seed) {
            var web = java.util.Arrays.stream(context.getBundles())
                    .filter(bundle -> "org.eclipse.kura.web2".equals(bundle.getSymbolicName()))
                    .findFirst().orElseThrow();
            web.loadClass("org.eclipse.kura.web.server.util.GwtComponentServiceInternal")
                    .getMethod("createFactoryComponentRecorded", String.class, String.class, String.class, java.util.Map.class)
                    .invoke(null, id, FACTORY, PID, java.util.Map.of("db.connector.url", URL));
        }
        var observed = context.getService(receipt).getOperationReceipt(id);
        if (observed.state() != ConfigurationOperationReceiptService.State.CORE_COMMITTED
                || !FACTORY.equals(observed.createdFactories().get(PID))) {
            throw new IllegalStateException("Original provider configuration did not commit");
        }
        context.ungetService(receipt);
        var reference = waitFor(context, H2DbService.class, "(kura.service.pid=" + PID + ")");
        var bundle = reference.getBundle();
        var db = context.getService(reference);
        try {
            String result = db.withConnection(connection -> {
                String actual = connection.getMetaData().getURL();
                if (!actual.startsWith(URL)) {
                    throw new SQLException("Provider opened an unexpected database");
                }
                try (var statement = connection.createStatement()) {
                    if (seed) {
                        statement.execute("CREATE TABLE r176_business (original_id VARCHAR(64) PRIMARY KEY, measured INTEGER NOT NULL)");
                        try (var insert = connection.prepareStatement("INSERT INTO r176_business VALUES (?, ?)")) {
                            insert.setString(1, id);
                            insert.setInt(2, 17621);
                            if (insert.executeUpdate() != 1) {
                                throw new SQLException("Expected one insertion");
                            }
                        }
                    }
                    try (var rows = statement.executeQuery("SELECT original_id, measured FROM r176_business")) {
                        if (!rows.next() || !id.equals(rows.getString(1)) || rows.getInt(2) != 17621 || rows.next()) {
                            throw new SQLException("Persisted test row differs");
                        }
                    }
                    return actual;
                }
            });
            return "main=" + ProcessHandle.current().pid() + "\n"
                   + "provider=" + bundle.getSymbolicName() + "\nurl=" + result + "\n"
                   + "operation=" + id + "\nreceipt=" + observed.state() + "\nrows=1\nmeasured=17621\n";
        } finally {
            context.ungetService(reference);
        }
    }

    private static <T> ServiceReference<T> waitFor(BundleContext context, Class<T> type, String filter) throws Exception {
        for (int n = 0; n < 200; n++) {
            var references = context.getServiceReferences(type, filter);
            if (references.size() == 1) {
                return references.iterator().next();
            }
            Thread.sleep(150);
        }
        throw new IllegalStateException("Provider did not become available: " + type.getName());
    }
}
