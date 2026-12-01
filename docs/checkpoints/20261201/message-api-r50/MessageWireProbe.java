package org.yofc.kura.r50;

import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;

import org.eclipse.kura.cloud.CloudPayloadProtoBufDecoder;
import org.eclipse.kura.cloudconnection.CloudConnectionManager;
import org.eclipse.kura.cloudconnection.factory.CloudConnectionFactory;
import org.eclipse.kura.configuration.ConfigurationService;
import org.eclipse.kura.configuration.Password;
import org.eclipse.kura.data.DataTransportService;
import org.eclipse.kura.marshalling.Unmarshaller;
import org.eclipse.kura.message.KuraApplicationTopic;
import org.eclipse.kura.message.KuraBirthPayload;
import org.eclipse.kura.message.KuraDeviceProfile;
import org.eclipse.kura.message.KuraPayload;
import org.eclipse.kura.system.SystemService;
import org.eclipse.paho.client.mqttv3.MqttClient;
import org.eclipse.paho.client.mqttv3.MqttMessage;
import org.eclipse.paho.client.mqttv3.persist.MemoryPersistence;
import org.osgi.framework.Bundle;
import org.osgi.framework.BundleActivator;
import org.osgi.framework.BundleContext;
import org.osgi.framework.FrameworkUtil;
import org.osgi.framework.ServiceReference;
import org.osgi.framework.Version;
import org.osgi.framework.wiring.BundleRevision;
import org.osgi.framework.wiring.BundleWiring;

public final class MessageWireProbe implements BundleActivator {
    private static final String MESSAGE_PACKAGE = "org.eclipse.kura.message";
    private static final String URI = "tcp://127.0.0.1:18950";
    private static final String OLD_METRIC = "kura_version";
    private static final String NEW_METRIC = "application_framework_version";
    private static final Path WORK = Path.of("/opt/eclipse/kura/data/r50-message-api");
    private static final String KAPUA_FACTORY = "org.eclipse.kura.core.cloud.factory.DefaultCloudServiceFactory";
    private static final String ECLIPSE_FACTORY = "org.eclipse.kura.cloudconnection.eclipseiot.mqtt.DefaultCloudConnectionFactory";
    private Thread worker;

    private record Packet(String topic, MqttMessage message) {
    }

    @Override
    public void start(BundleContext context) {
        worker = Thread.ofPlatform().name("r50-message-wire-probe").daemon().start(() -> {
            try (var out = new PrintWriter(Files.newBufferedWriter(WORK.resolve("matrix.tsv")), true)) {
                run(context, out);
                out.println("result\tPASS");
            } catch (Throwable error) {
                try (var out = new PrintWriter(Files.newBufferedWriter(WORK.resolve("failure")))) {
                    error.printStackTrace(out);
                } catch (Exception ignored) {
                    // A missing result fails acceptance.
                }
            }
        });
    }

    @Override
    public void stop(BundleContext context) {
        worker.interrupt();
    }

    private static void run(BundleContext context, PrintWriter out) throws Exception {
        var config = context.getService(waitFor(context, ConfigurationService.class, null));
        var system = context.getService(waitFor(context, SystemService.class, null));
        var api = FrameworkUtil.getBundle(KuraBirthPayload.class);
        check(api.getSymbolicName().equals("org.eclipse.kura.api"), "actual packaged API bundle");
        try {
            api.loadClass(MESSAGE_PACKAGE + ".KuraTopic");
            throw new AssertionError("Removed KuraTopic remains visible");
        } catch (ClassNotFoundException expected) {
            // The API's old topic type is gone.
        }
        for (Class<?> target : new Class<?>[] { KuraBirthPayload.class, KuraDeviceProfile.class }) {
            try {
                target.getMethod("getKuraVersion");
                throw new AssertionError("Deprecated method remains in " + target.getName());
            } catch (NoSuchMethodException expected) {
                // The retained framework getter is used below.
            }
        }
        var legacy = new KuraBirthPayload();
        legacy.addMetric(OLD_METRIC, "legacy-5.6.2");
        check("legacy-5.6.2".equals(legacy.getApplicationFrameworkVersion()), "legacy-only BIRTH still readable");
        legacy.addMetric(NEW_METRIC, "current-6.0.0");
        check("current-6.0.0".equals(legacy.getApplicationFrameworkVersion()), "current BIRTH field has precedence");
        out.printf("legacy-api-removed\t%s\tlegacy-fallback-and-modern-precedence%n", api.getVersion());

        var decoder = context.getService(waitFor(context, Unmarshaller.class,
                "(kura.service.pid=org.eclipse.kura.json.marshaller.unmarshaller.provider)"));
        for (boolean kapua : new boolean[] { true, false }) {
            String provider = kapua ? "kapua" : "eclipseiot";
            for (boolean proto : new boolean[] { false, true }) {
                String suffix = proto ? "pb" : "json";
                String pid = "fixture.r50." + provider + "." + suffix;
                String client = "r50-" + provider + "-" + suffix;
                String encoding = proto ? "kura-protobuf" : "simple-json";
                String expectedBundle = "org.eclipse.kura.cloudconnection." + provider + ".mqtt.provider";
                var factory = context.getService(waitFor(context, CloudConnectionFactory.class,
                        "(service.pid=" + (kapua ? KAPUA_FACTORY : ECLIPSE_FACTORY) + ")"));
                factory.createConfiguration(pid, "R50 message API isolated fixture", null);
                var stack = factory.getStackComponentsPids(pid);
                check(stack.size() == 3 && stack.stream().noneMatch(java.util.Objects::isNull), "real three-member stack");

                var transport = context.getService(waitFor(context, DataTransportService.class, filter(stack.get(2))));
                var managerRef = waitFor(context, CloudConnectionManager.class, filter(pid));
                var manager = context.getService(managerRef);
                var providerBundle = managerRef.getBundle();
                check(expectedBundle.equals(providerBundle.getSymbolicName()), "selected production provider " + pid);
                checkMessageWire(providerBundle, api);
                checkTopic(providerBundle, kapua);

                update(config, stack.get(2), Map.of("broker-url", URI, "client-id", client,
                        "topic.context.account-name", "r50-account", "timeout", 4, "username", "r50-fixture",
                        "password", new Password("isolated-r50-mqtt".toCharArray()),
                        "lwt.topic", "r50-lwt/" + client));
                var managerProperties = new HashMap<String, Object>();
                managerProperties.put("payload.encoding", encoding);
                if (kapua) {
                    managerProperties.put("topic.control-prefix", "EDC");
                    managerProperties.put("encode.gzip", false);
                }
                update(config, pid, managerProperties);
                var queue = new LinkedBlockingQueue<Packet>();
                try (var observer = new MqttClient(URI, "observe-" + client, new MemoryPersistence())) {
                    observer.connect();
                    observer.subscribe("#", 1, (topic, message) -> {
                        if (topic.endsWith("/MQTT/BIRTH")) {
                            queue.add(new Packet(topic, message));
                        }
                    });
                    await(() -> URI.equals(transport.getBrokerUrl()) && client.equals(transport.getClientId())
                            && encoding.equals(managerRef.getProperty("payload.encoding")), "actual transport/encoding configuration");
                    check(!manager.isConnected(), "configured manager starts disconnected");
                    manager.connect();
                    var packet = queue.poll(15, TimeUnit.SECONDS);
                    check(packet != null, "actual MQTT BIRTH delivery for " + pid);
                    String expectedTopic = kapua ? "EDC/r50-account/" + client + "/MQTT/BIRTH" : "e///MQTT/BIRTH";
                    check(expectedTopic.equals(packet.topic()), "original BIRTH topic layout " + packet.topic());
                    check(packet.message().getQos() == 1, "actual QoS 1 BIRTH");
                    KuraPayload payload;
                    if (proto) {
                        var registered = context.getService(waitFor(context, CloudPayloadProtoBufDecoder.class, filter(pid)));
                        payload = registered.buildFromByteArray(packet.message().getPayload());
                    } else {
                        payload = decoder.unmarshal(new String(packet.message().getPayload(), StandardCharsets.UTF_8),
                                KuraPayload.class);
                    }
                    String expected = system.getKuraVersion();
                    check(expected.equals(payload.getMetric(OLD_METRIC)), "legacy wire field on " + pid);
                    check(expected.equals(payload.getMetric(NEW_METRIC)), "modern wire field on " + pid);
                    check("Kura".equalsIgnoreCase(String.valueOf(payload.getMetric("application_framework"))),
                            "framework field on " + pid);
                    out.printf("%s\t%s\tmessage-package=2.0.0\tqos=%s\t%s\tversion=%s%n",
                            provider, encoding, packet.message().getQos(), packet.topic(), expected);
                    manager.disconnect();
                    observer.disconnect();
                }
            }
        }
    }

    private static void checkTopic(Bundle provider, boolean kapua) throws Exception {
        String type = kapua ? "org.eclipse.kura.core.cloud.KuraTopicImpl"
                : "org.eclipse.kura.internal.cloudconnection.eclipseiot.mqtt.cloud.ControlTopic";
        String topic = kapua ? "EDC/r50-account/device/APP/path/sample" : "c/r50-account/device/req/id/APP/path/sample";
        String prefix = kapua ? "EDC" : "c";
        var parsed = (KuraApplicationTopic) provider.loadClass(type).getConstructor(String.class, String.class)
                .newInstance(topic, prefix);
        check("APP".equals(parsed.getApplicationId()) && "path/sample".equals(parsed.getApplicationTopic()),
                "new topic API preserves application's routing");
    }

    private static void checkMessageWire(Bundle consumer, Bundle api) {
        var wire = consumer.adapt(BundleWiring.class).getRequiredWires(BundleRevision.PACKAGE_NAMESPACE).stream()
                .filter(link -> MESSAGE_PACKAGE.equals(link.getCapability().getAttributes().get(BundleRevision.PACKAGE_NAMESPACE)))
                .findFirst().orElseThrow();
        check(wire.getProvider().getBundle() == api, "real consumer wired to the packaged API");
        check(Version.parseVersion("2.0.0").equals(wire.getCapability().getAttributes().get("version")),
                "real consumer resolved message API 2.0.0");
    }

    private static void update(ConfigurationService service, String pid, Map<String, Object> values) throws Exception {
        var properties = new HashMap<>(service.getComponentConfiguration(pid).getConfigurationProperties());
        properties.putAll(values);
        service.updateConfiguration(pid, properties, true);
    }

    private static String filter(String pid) {
        return "(kura.service.pid=" + pid + ")";
    }

    private static <T> ServiceReference<T> waitFor(BundleContext context, Class<T> api, String filter) throws Exception {
        long deadline = System.nanoTime() + Duration.ofSeconds(20).toNanos();
        do {
            var matches = context.getServiceReferences(api, filter);
            if (!matches.isEmpty()) {
                return matches.iterator().next();
            }
            Thread.sleep(50);
        } while (System.nanoTime() < deadline);
        throw new AssertionError("Missing service " + api.getName() + " " + filter);
    }

    private static void await(java.util.concurrent.Callable<Boolean> predicate, String label) throws Exception {
        long deadline = System.nanoTime() + Duration.ofSeconds(15).toNanos();
        do {
            if (predicate.call()) {
                return;
            }
            Thread.sleep(50);
        } while (System.nanoTime() < deadline);
        throw new AssertionError(label);
    }

    private static void check(boolean condition, String label) {
        if (!condition) {
            throw new AssertionError(label);
        }
    }
}
