package test.r205;

import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.attribute.BasicFileAttributes;
import java.security.KeyStore;
import java.security.MessageDigest;
import java.security.Signature;
import java.util.Arrays;
import java.util.Base64;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;
import javax.security.auth.x500.X500Principal;
import org.eclipse.kura.configuration.ConfigurationOperationReceiptService;
import org.eclipse.kura.configuration.ConfigurationRevisionService;
import org.eclipse.kura.configuration.ConfigurationService;
import org.eclipse.kura.configuration.Password;
import org.eclipse.kura.security.keystore.KeystoreService;
import org.osgi.framework.BundleActivator;
import org.osgi.framework.BundleContext;
import org.osgi.framework.Constants;
import org.osgi.framework.ServiceReference;
import org.osgi.framework.wiring.BundleWiring;
import org.osgi.service.cm.Configuration;
import org.osgi.service.cm.ConfigurationAdmin;
import org.osgi.service.component.runtime.ServiceComponentRuntime;
import org.osgi.service.component.runtime.dto.ComponentConfigurationDTO;

public final class FilesystemFactoryProbe implements BundleActivator {
    private static final Path OUTPUT = Path.of("/opt/eclipse/kura/data/r205-factory");
    private static final Path STORE = OUTPUT.resolve("store.p12");
    private static final String FACTORY = "org.eclipse.kura.core.keystore.FilesystemKeystoreServiceImpl";
    private static final String ALIAS = "r205-private-key";
    private Thread worker;

    @Override
    public void start(BundleContext context) {
        worker = Thread.ofPlatform().name("r205-filesystem-factory").daemon().start(() -> {
            while (!Thread.currentThread().isInterrupted()) {
                try {
                    Path trigger = OUTPUT.resolve("run");
                    if (!Files.exists(trigger)) {
                        Thread.sleep(100);
                        continue;
                    }
                    String[] input = Files.readString(trigger).strip().split(" ");
                    require(input.length == 4, "invalid trigger");
                    String phase = input[0];
                    require(List.of("create", "cold", "remove", "absent").contains(phase), "invalid phase");
                    require(input[1].startsWith("op-") && UUID.fromString(input[1].substring(3)).toString().equals(input[1].substring(3)), "invalid original create ID");
                    require(input[2].matches("r205-[a-f0-9]{12}"), "invalid logical PID");
                    require(input[3].startsWith("op-") && UUID.fromString(input[3].substring(3)).toString().equals(input[3].substring(3)), "invalid delete ID");
                    if (Files.exists(OUTPUT.resolve(phase + ".dispatch"))) {
                        Thread.sleep(100);
                        continue;
                    }
                    Files.createFile(OUTPUT.resolve(phase + ".dispatch"));
                    try (var log = new PrintWriter(Files.newBufferedWriter(OUTPUT.resolve(phase + ".receipt")), true)) {
                        exercise(context, log, phase, input[1], input[2], input[3]);
                    }
                    Files.createFile(OUTPUT.resolve(phase + ".passed"));
                } catch (InterruptedException stopped) {
                    Thread.currentThread().interrupt();
                } catch (Throwable failure) {
                    try (var log = new PrintWriter(Files.newBufferedWriter(OUTPUT.resolve("failure")))) {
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

    private static void exercise(BundleContext context, PrintWriter log, String phase,
            String request, String pid, String deletion) throws Exception {
        var ca = service(context, ConfigurationAdmin.class);
        var receipts = service(context, ConfigurationOperationReceiptService.class);
        var revisions = service(context, ConfigurationRevisionService.class);
        var configuration = service(context, ConfigurationService.class);
        var scr = service(context, ServiceComponentRuntime.class);
        String filter = "(" + ConfigurationService.KURA_SERVICE_PID + "=" + pid + ")";
        var ui = Arrays.stream(context.getBundles()).filter(bundle -> "org.eclipse.kura.web2".equals(bundle.getSymbolicName()))
                .findFirst().orElseThrow();
        Class<?> entry = ui.loadClass("org.eclipse.kura.web.server.util.GwtComponentServiceInternal");
        String password = Files.readString(OUTPUT.resolve("store-password")).strip();
        require(password.length() == 48, "invalid isolated password input");
        log.println("phase=" + phase + " MainPID=" + ProcessHandle.current().pid());
        log.println("create=" + request + " delete=" + deletion + " logicalPid=" + pid);
        log.println("gwt=" + ui.getLocation());
        for (var wire : context.getBundle().adapt(BundleWiring.class).getRequiredWires("osgi.wiring.package")) {
            String imported = (String) wire.getCapability().getAttributes().get("osgi.wiring.package");
            if (imported.startsWith("org.eclipse.kura.")) {
                log.println("wire=" + imported + " exporter=" + wire.getProviderWiring().getBundle().getSymbolicName()
                        + " version=" + wire.getCapability().getAttributes().get("version"));
            }
        }

        if (phase.equals("create")) {
            require(none(ca.listConfigurations(filter)) && !Files.exists(STORE), "factory or store already exists");
            require(receipts.getOperationReceipt(request).state() == ConfigurationOperationReceiptService.State.NOT_FOUND,
                    "create ID already reserved");
            entry.getMethod("createFactoryComponentRecorded", String.class, String.class, String.class, Map.class)
                    .invoke(null, request, FACTORY, pid,
                            Map.of("keystore.path", STORE.toString(), "keystore.password", new Password(password),
                                    "randomize.password", false, "crl.management.enabled", false));
        }
        var original = receipts.getOperationReceipt(request);
        require(original.state() == ConfigurationOperationReceiptService.State.CORE_COMMITTED, "original create not committed");
        require(original.createdFactories().equals(Map.of(pid, FACTORY)), "wrong original factory receipt");
        require(!original.businessHealthVerified(), "configuration receipt asserted provider health");

        if (phase.equals("remove")) {
            require(receipts.getOperationReceipt(deletion).state() == ConfigurationOperationReceiptService.State.NOT_FOUND,
                    "delete ID already reserved");
            String revision = revisions.readRevision(pid).revision();
            require(revision.matches("[a-f0-9]{64}"), "invalid current revision");
            entry.getMethod("deleteFactoryConfigurationRecorded", String.class, String.class, String.class)
                    .invoke(null, deletion, pid, revision);
        }
        if (phase.equals("remove") || phase.equals("absent")) {
            for (int attempt = 0; attempt < 100 && (!none(ca.listConfigurations(filter))
                    || !context.getServiceReferences(KeystoreService.class, filter).isEmpty()); attempt++) {
                Thread.sleep(50);
            }
            require(none(ca.listConfigurations(filter)), "deleted logical PID remains in CM");
            require(context.getServiceReferences(KeystoreService.class, filter).isEmpty(), "deleted provider remains registered");
            require(receipts.getOperationReceipt(deletion).state() == ConfigurationOperationReceiptService.State.CORE_COMMITTED,
                    "original delete not committed");
            log.println("delete=CORE_COMMITTED cmAbsent=true providerAbsent=true");
            var disk = loadDisk(password);
            verifySignature(disk, request, phase);
            verifyStoredIdentity(disk, log, phase);
            require(hash(STORE).equals(Files.readString(OUTPUT.resolve("created-store.sha256")).strip()), "retained store bytes changed");
            require(fileKey().equals(Files.readString(OUTPUT.resolve("created-store.inode")).strip()), "retained store inode changed");
            return;
        }

        Configuration cm = only(ca.listConfigurations(filter));
        require(FACTORY.equals(cm.getFactoryPid()), "wrong CM factory");
        require(STORE.toString().equals(cm.getProperties().get("keystore.path")), "wrong store path");
        Object rawPassword = cm.getProperties().get("keystore.password");
        require(rawPassword instanceof String && !password.equals(rawPassword), "CM contains an unprotected password");
        var logical = configuration.getComponentConfiguration(pid).getConfigurationProperties().get("keystore.password");
        require(logical instanceof Password && Arrays.equals(((Password) logical).getPassword(), password.toCharArray()),
                "logical password differs from isolated input");
        long count = cm.getChangeCount();
        var reference = only(context.getServiceReferences(KeystoreService.class, filter).toArray(ServiceReference<?>[]::new));
        long componentId = (Long) reference.getProperty("component.id");
        long serviceId = (Long) reference.getProperty(Constants.SERVICE_ID);
        int before = state(scr, componentId, serviceId);
        var using = reference.getUsingBundles();
        var consumers = using == null ? List.<String>of()
                : Arrays.stream(using).map(bundle -> bundle.getSymbolicName()).sorted().toList();
        require(before == ComponentConfigurationDTO.SATISFIED || before == ComponentConfigurationDTO.ACTIVE,
                "delayed service is unavailable before explicit consumer");
        require(!consumers.contains(context.getBundle().getSymbolicName()), "probe already acquired provider");
        log.println("beforeState=" + before + " consumers=" + consumers);
        log.println("provider=" + reference.getBundle().getSymbolicName() + " location=" + reference.getBundle().getLocation());
        @SuppressWarnings("unchecked")
        var typed = (ServiceReference<KeystoreService>) reference;
        var keystore = Objects.requireNonNull(context.getService(typed));
        try {
            require(state(scr, componentId, serviceId) == ComponentConfigurationDTO.ACTIVE, "consumer did not activate provider");
            if (phase.equals("create")) {
                require(keystore.getAliases().isEmpty(), "store is not initially empty");
                keystore.createKeyPair(ALIAS, "RSA", 2048, "SHA256WithRSA", "CN=" + pid + ",O=YOFC");
            }
            var keyStore = keystore.getKeyStore();
            verifySignature(keyStore, request, phase);
            var csr = keystore.getCSR(ALIAS, new X500Principal("CN=" + pid + ",O=YOFC"), "SHA256WithRSA");
            Files.writeString(OUTPUT.resolve(phase + ".public.csr"), csr);
            require(keystore.getAliases().contains(ALIAS), "provider lost private-key alias");
            var disk = loadDisk(password);
            require(Arrays.equals(disk.getCertificate(ALIAS).getEncoded(), keyStore.getCertificate(ALIAS).getEncoded()),
                    "disk certificate differs from provider");
            verifySignature(disk, request, phase);
            verifyStoredIdentity(disk, log, phase);
            String digest = hash(STORE);
            if (phase.equals("create")) {
                Files.writeString(OUTPUT.resolve("created-store.sha256"), digest + "\n");
                Files.writeString(OUTPUT.resolve("created-store.inode"), fileKey() + "\n");
            } else {
                require(digest.equals(Files.readString(OUTPUT.resolve("created-store.sha256")).strip()), "cold store changed");
                require(fileKey().equals(Files.readString(OUTPUT.resolve("created-store.inode")).strip()), "cold store inode changed");
            }
            require(cm.getChangeCount() == count, "business use changed original CM");
            log.println("createReceipt=CORE_COMMITTED afterState=ACTIVE serviceId=" + serviceId + " componentId=" + componentId);
            log.println("cmPid=" + cm.getPid() + " changeCount=" + count + " businessReadWriteVerified=true");
        } finally {
            context.ungetService(typed);
        }
        try (var paths = Files.list(Path.of("/opt/eclipse/kura/user/snapshots"))) {
            for (var path : paths.filter(path -> path.toString().endsWith(".xml")).toList()) {
                require(!Files.readString(path).contains(password), "snapshot contains isolated clear password");
            }
        }
        log.println("snapshotClearPasswordAbsent=true");
    }

    private static KeyStore loadDisk(String password) throws Exception {
        var disk = KeyStore.getInstance("PKCS12");
        try (var input = Files.newInputStream(STORE)) {
            disk.load(input, password.toCharArray());
        }
        require(disk.isKeyEntry(ALIAS), "private-key entry missing from disk");
        return disk;
    }

    private static void verifySignature(KeyStore store, String request, String phase) throws Exception {
        var signer = Signature.getInstance("SHA256WithRSA");
        var key = (java.security.PrivateKey) store.getKey(ALIAS,
                Files.readString(OUTPUT.resolve("store-password")).strip().toCharArray());
        byte[] data = (request + ":" + phase).getBytes(StandardCharsets.UTF_8);
        signer.initSign(key);
        signer.update(data);
        byte[] signature = signer.sign();
        signer.initVerify(store.getCertificate(ALIAS).getPublicKey());
        signer.update(data);
        require(signer.verify(signature), "actual private-key signature failed");
    }

    private static void verifyStoredIdentity(KeyStore store, PrintWriter log, String phase) throws Exception {
        byte[] certificate = store.getCertificate(ALIAS).getEncoded();
        String fingerprint = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(certificate));
        String pem = "-----BEGIN CERTIFICATE-----\n"
                + Base64.getMimeEncoder(64, new byte[] { 10 }).encodeToString(certificate)
                + "\n-----END CERTIFICATE-----\n";
        Files.writeString(OUTPUT.resolve(phase + ".public.pem"), pem);
        log.println("certificateSha256=" + fingerprint + " storeSha256=" + hash(STORE) + " storeFileKey=" + fileKey());
        log.println("privateKeySignatureVerified=true");
    }

    private static String hash(Path path) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(path)));
    }

    private static String fileKey() throws Exception {
        return Files.readAttributes(STORE, BasicFileAttributes.class).fileKey().toString();
    }

    private static int state(ServiceComponentRuntime runtime, long component, long service) {
        return runtime.getComponentDescriptionDTOs().stream()
                .filter(description -> description.name.equals(FACTORY) && !description.immediate)
                .flatMap(description -> runtime.getComponentConfigurationDTOs(description).stream())
                .filter(dto -> dto.id == component && dto.service != null && dto.service.id == service)
                .findFirst().orElseThrow().state;
    }

    private static <T> T service(BundleContext context, Class<T> type) {
        return Objects.requireNonNull(context.getService(Objects.requireNonNull(context.getServiceReference(type))));
    }

    private static <T> T only(T[] values) {
        require(values != null && values.length == 1, "expected exactly one match");
        return values[0];
    }

    private static boolean none(Object[] values) {
        return values == null || values.length == 0;
    }

    private static void require(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }
}
