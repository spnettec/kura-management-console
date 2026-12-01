package testing.yofc.r35;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.KeyStore.TrustedCertificateEntry;
import java.security.cert.CertificateFactory;
import java.util.HashMap;
import java.util.Map;

import org.eclipse.kura.cloudconnection.CloudConnectionManager;
import org.eclipse.kura.cloudconnection.factory.CloudConnectionFactory;
import org.eclipse.kura.configuration.ConfigurableComponent;
import org.eclipse.kura.configuration.ConfigurationService;
import org.eclipse.kura.configuration.Password;
import org.eclipse.kura.data.DataTransportService;
import org.eclipse.kura.security.keystore.KeystoreService;
import org.eclipse.kura.ssl.SslManagerService;
import org.osgi.framework.BundleActivator;
import org.osgi.framework.BundleContext;
import org.osgi.framework.FrameworkUtil;

public final class MqttDeploymentConfiguration implements BundleActivator {
    private static final Path WORK = Path.of("/opt/eclipse/kura/data/system-update-r35");
    private static final String CLOUD = "yofc-r35-cloud";
    private static final String DEPLOYMENT = "org.eclipse.kura.core.deployment.CloudDeploymentHandlerV2";
    private static final String TRUST = "yofc-r35-broker-trust";
    private static final String TLS = "yofc-r35-mqtt-tls";
    private static final String URL = "ssl://r35-broker:8883";
    private Thread worker;

    @Override
    public void start(BundleContext context) {
        this.worker = new Thread(() -> configure(context), "r35-fixture-configuration");
        this.worker.setDaemon(true);
        this.worker.start();
    }

    @Override
    public void stop(BundleContext context) throws InterruptedException {
        this.worker.interrupt();
        this.worker.join(2_000);
    }

    private static void configure(BundleContext context) {
        try {
            var config = service(context, ConfigurationService.class, null);
            configureFactory(config, "org.eclipse.kura.core.keystore.FilesystemKeystoreServiceImpl", TRUST,
                    new HashMap<>(Map.of("keystore.path", WORK.resolve("mqtt-trust.p12").toString(),
                            "keystore.password", new Password(Files.readString(WORK.resolve("trust.pin")).strip()),
                            "randomize.password", false, "crl.management.enabled", false)));
            var keystore = service(context, KeystoreService.class, pid(TRUST));
            try (var ca = Files.newInputStream(WORK.resolve("mqtt-ca.crt"))) {
                var certificate = CertificateFactory.getInstance("X.509").generateCertificate(ca);
                keystore.setEntry("isolated-broker-ca", new TrustedCertificateEntry(certificate));
            }
            configureFactory(config, "org.eclipse.kura.ssl.SslManagerService", TLS,
                    new HashMap<>(Map.of("ssl.default.protocol", "TLS", "ssl.hostname.verification", true,
                            "KeystoreService.target", pid(TRUST), "TruststoreKeystoreService.target", pid(TRUST))));
            var ssl = service(context, SslManagerService.class, pid(TLS));
            if (ssl.getSSLSocketFactory() == null) {
                throw new IOException("Kura TLS socket factory unavailable");
            }

            if (!config.getConfigurableComponentPids().contains("org.eclipse.kura.db.H2DbService")) {
                config.createFactoryConfiguration("org.eclipse.kura.core.db.H2DbService", "org.eclipse.kura.db.H2DbService",
                        new HashMap<>(Map.of("db.connector.url", "jdbc:h2:file:" + WORK.resolve("messages"))), false);
            }
            var factory = service(context, CloudConnectionFactory.class,
                    "(service.pid=org.eclipse.kura.core.cloud.factory.DefaultCloudServiceFactory)");
            if (!config.getConfigurableComponentPids().contains(CLOUD)) {
                factory.createConfiguration(CLOUD, "R35 MQTT transport fixture", "Dedicated TLS broker");
            }
            var manager = service(context, CloudConnectionManager.class, pid(CLOUD));
            for (int i = 0; !config.getConfigurableComponentPids().contains(CLOUD) && i < 100; i++) {
                Thread.sleep(100);
            }
            if (!config.getConfigurableComponentPids().contains(CLOUD)) {
                throw new IOException("Cloud configuration tracker has not registered the endpoint");
            }
            var stack = factory.getStackComponentsPids(CLOUD);
            if (stack.size() != 3 || !stack.getFirst().equals(CLOUD)) {
                throw new IOException("Unexpected Kapua stack");
            }
            String transportPid = stack.get(2);
            config.updateConfiguration(transportPid, new HashMap<>(Map.of("broker-url", URL,
                    "username", "r35-gateway",
                    "password", new Password(Files.readString(WORK.resolve("gateway.pin")).strip()),
                    "client-id", "r35-gateway", "topic.context.account-name", "r35-account",
                    "SslManagerService.target", pid(TLS), "timeout", 3)), false);
            config.updateConfiguration(CLOUD, new HashMap<>(Map.of("topic.control-prefix", "EDC",
                    "payload.encoding", "simple-json", "encode.gzip", false)), false);
            config.updateConfiguration(DEPLOYMENT, new HashMap<>(Map.of("downloads.directory",
                    WORK.resolve("downloads").toString(), "DataTransportService.target", pid(transportPid))), false);
            var wired = service(context, ConfigurableComponent.class, "(service.pid=" + DEPLOYMENT + ")");
            if (!wired.getClass().getName().equals(DEPLOYMENT)) {
                throw new IOException("Deployment DS component unavailable");
            }
            var transport = service(context, DataTransportService.class, pid(transportPid));
            for (int i = 0; !URL.equals(transport.getBrokerUrl()) && i < 100; i++) {
                Thread.sleep(100);
            }
            if (!URL.equals(transport.getBrokerUrl()) || !"r35-gateway".equals(transport.getClientId())) {
                throw new IOException("MQTT transport configuration has not taken effect");
            }
            var effective = config.getComponentConfiguration(CLOUD).getConfigurationProperties();
            if (!"EDC".equals(effective.get("topic.control-prefix")) || !"simple-json".equals(effective.get("payload.encoding"))) {
                throw new IOException("Cloud control prefix and encoding have not been configured");
            }
            manager.connect();
            if (!manager.isConnected()) {
                throw new IOException("Kura MQTT connection unavailable");
            }
            Files.writeString(WORK.resolve("ready"), "SSL factory=" + FrameworkUtil.getBundle(ssl.getClass()).getSymbolicName()
                    + "\nTrust alias=isolated-broker-ca\nHostname verification=true\nDeployment DS=" + wired.getClass().getName()
                    + "\nCloud=" + CLOUD + "\nMQTT=" + URL + "\nTransport=" + transportPid + "\n");
        } catch (Exception failure) {
            try {
                Files.writeString(WORK.resolve("configuration-error"), failure.getClass().getName() + " " + failure.getMessage());
            } catch (IOException ignored) {
            }
            failure.printStackTrace(System.err);
        }
    }

    private static void configureFactory(ConfigurationService config, String factory, String pid,
            Map<String, Object> properties) throws Exception {
        if (config.getConfigurableComponentPids().contains(pid)) {
            config.updateConfiguration(pid, properties, false);
        } else {
            config.createFactoryConfiguration(factory, pid, properties, false);
        }
    }

    private static String pid(String pid) {
        return "(kura.service.pid=" + pid + ")";
    }

    private static <T> T service(BundleContext context, Class<T> type, String filter) throws Exception {
        for (int attempt = 0; attempt < 200; attempt++) {
            for (var reference : context.getServiceReferences(type, filter)) {
                T found = context.getService(reference);
                if (found != null) {
                    return found;
                }
            }
            Thread.sleep(100);
        }
        throw new IOException("OSGi service unavailable: " + type.getName() + " " + filter);
    }
}
