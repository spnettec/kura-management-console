package test.r177b;

import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.Arrays;
import java.util.HexFormat;
import java.util.Map;
import org.eclipse.kura.configuration.ConfigurationOperationReceiptService;
import org.eclipse.kura.configuration.Password;
import org.eclipse.kura.db.BaseDbService;
import org.eclipse.kura.message.store.provider.MessageStoreProvider;
import org.osgi.framework.BundleActivator;
import org.osgi.framework.BundleContext;
import org.osgi.framework.ServiceReference;

public final class SqlcipherProbe implements BundleActivator {
    private static final Path DATA = Path.of("/opt/eclipse/kura/data/r177b-sqlcipher-evidence");
    private static final String PID = "r177b-sqlcipher-messages";
    private static final String FILTER = "(kura.service.pid=" + PID + ")";
    private static final String FACTORY = "org.eclipse.kura.db.SQLiteDbService";
    private static final String TOPIC = "r177b/sqlcipher";
    private Thread worker;

    @Override
    public void start(BundleContext context) {
        worker = Thread.ofPlatform().name("r177b-sqlcipher-test").daemon().start(() -> {
            for (String phase : new String[]{"seed", "read"}) {
                try {
                    Path trigger = DATA.resolve(phase + ".request");
                    while (!Files.exists(trigger)) {
                        Thread.sleep(100);
                    }
                    Path dispatch = DATA.resolve(phase + ".dispatched");
                    if (Files.exists(dispatch)) {
                        continue;
                    }
                    Files.createFile(dispatch);
                    String id = Files.readString(trigger).strip();
                    if (!id.matches("op-[a-f0-9-]{36}")) {
                        throw new IllegalArgumentException("Expected the isolated operation ID");
                    }
                    String result = exercise(context, phase, id);
                    Files.writeString(DATA.resolve(phase + ".passed"), result);
                } catch (InterruptedException stopped) {
                    Thread.currentThread().interrupt();
                    return;
                } catch (Exception failure) {
                    try (var output = new PrintWriter(Files.newBufferedWriter(DATA.resolve(phase + ".failed")))) {
                        // Product exceptions may include provider configuration. Keep diagnostics private.
                        failure.printStackTrace(output);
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

    private static String exercise(BundleContext context, String phase, String id) throws Exception {
        var receipts = waitFor(context, ConfigurationOperationReceiptService.class, null);
        if (phase.equals("seed")) {
            var web = Arrays.stream(context.getBundles())
                    .filter(bundle -> "org.eclipse.kura.web2".equals(bundle.getSymbolicName()))
                    .findFirst().orElseThrow();
            var key = new Password(HexFormat.of().formatHex(new SecureRandom().generateSeed(24)));
            web.loadClass("org.eclipse.kura.web.server.util.GwtComponentServiceInternal")
                    .getMethod("createFactoryComponentRecorded", String.class, String.class, String.class, Map.class)
                    .invoke(null, id, FACTORY, PID, Map.of(
                            "db.mode", "PERSISTED", "db.path", DATA.resolve("business.sqlite").toString(),
                            "db.key", key, "db.key.format", "ASCII",
                            "delete.db.files.on.failure", false,
                            "db.defrag.enabled", false, "db.wal.checkpoint.enabled", false));
        }
        var receipt = context.getService(receipts).getOperationReceipt(id);
        context.ungetService(receipts);
        if (receipt.state() != ConfigurationOperationReceiptService.State.CORE_COMMITTED
                || !FACTORY.equals(receipt.createdFactories().get(PID))) {
            throw new IllegalStateException("Original SQLite configuration did not commit");
        }

        var nativeDb = waitFor(context, BaseDbService.class, FILTER);
        var jdbc = context.getService(nativeDb);
        String cipher;
        var connection = jdbc.getConnection();
        try (var statement = connection.createStatement(); var result = statement.executeQuery("PRAGMA cipher_version")) {
            if (!result.next() || !result.getString(1).startsWith("4.")) {
                throw new IllegalStateException("Expected the actual SQLCipher engine");
            }
            cipher = result.getString(1);
        } finally {
            jdbc.close(connection);
            context.ungetService(nativeDb);
        }
        var provider = waitFor(context, MessageStoreProvider.class, FILTER);
        var store = context.getService(provider).openMessageStore("r177b_business");
        try {
            byte[] payload = ("original-r177b-business:" + id).getBytes(StandardCharsets.UTF_8);
            if (!phase.equals("read")) {
                if (store.getMessageCount() != 0) {
                    throw new IllegalStateException("Expected an empty fixture");
                }
                store.store(TOPIC, payload, 1, true, 7);
            }
            var message = store.getNextMessage().orElseThrow();
            if (store.getMessageCount() != 1 || !TOPIC.equals(message.getTopic()) || message.getQos() != 1
                    || !message.isRetain() || message.getPriority() != 7 || !Arrays.equals(payload, message.getPayload())) {
                throw new IllegalStateException("Original persisted message differs");
            }
            var driver = Arrays.stream(context.getBundles())
                    .filter(bundle -> "org.xerial.sqlite-jdbc".equals(bundle.getSymbolicName()))
                    .findFirst().orElseThrow();
            return "main=" + ProcessHandle.current().pid() + "\n"
                    + "provider=" + provider.getBundle().getSymbolicName() + "\n"
                    + "providerVersion=" + provider.getBundle().getVersion() + "\n"
                    + "driverVersion=" + driver.getVersion() + "\ncipherVersion=" + cipher + "\n"
                    + "operation=" + id + "\nreceipt=" + receipt.state() + "\nmessageId=" + message.getId()
                    + "\nqos=" + message.getQos() + "\npriority=" + message.getPriority()
                    + "\nsha256=" + HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(payload)) + "\n";
        } finally {
            store.close();
            context.ungetService(provider);
        }
    }

    private static <T> ServiceReference<T> waitFor(BundleContext context, Class<T> type, String filter) throws Exception {
        for (int n = 0; n < 300; n++) {
            var references = context.getServiceReferences(type, filter);
            if (references.size() == 1) {
                return references.iterator().next();
            }
            Thread.sleep(150);
        }
        throw new IllegalStateException("Provider did not become available: " + type.getName());
    }
}
