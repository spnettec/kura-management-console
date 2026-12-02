package org.yofc.kura.r133;

import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.HashMap;
import java.util.Map;
import java.util.Properties;

import org.eclipse.kura.configuration.ConfigurationRevisionService;
import org.eclipse.kura.configuration.ConfigurationService;
import org.osgi.framework.BundleActivator;
import org.osgi.framework.BundleContext;

public final class NatFixture implements BundleActivator {
    private static final String PID = "org.eclipse.kura.net.admin.NetworkConfigurationService";
    private static final String ETHERNET = "ETHERNET";

    @Override
    public void start(BundleContext context) {
        Thread worker = new Thread(() -> configure(context), "r133-network-role-fixture");
        worker.setDaemon(true);
        worker.start();
    }

    private void configure(BundleContext context) {
        Path fixture = Path.of(System.getProperty("kura.home"), "data", "r133-acceptance-v2");
        try (InputStream input = Files.newInputStream(fixture.resolve("role-input.properties"))) {
            Properties source = new Properties();
            source.load(input);
            String primary = interfaceName(source.getProperty("primary"));
            String lan = interfaceName(source.getProperty("lan"));
            String wan = interfaceName(source.getProperty("wan"));
            String wanB = interfaceName(source.getProperty("wan.b"));
            if (java.util.Set.of(lan, wan, wanB, primary).size() != 4) {
                throw new IllegalArgumentException("roles must be on isolated devices");
            }
            var configRef = context.getServiceReference(ConfigurationService.class);
            var revisionsRef = context.getServiceReference(ConfigurationRevisionService.class);
            var config = context.getService(configRef);
            var revisions = context.getService(revisionsRef);
            try {
                var original = config.getComponentConfiguration(PID);
                if (original == null || !PID.equals(original.getPid())) {
                    throw new IllegalStateException("installed network component unavailable");
                }
                String initial = revisions.readRevision(PID).revision();
                var props = new HashMap<String, Object>(original.getConfigurationProperties());
                props.put("net.interfaces", "lo," + lan + "," + wan + "," + wanB);
                props.put("net.interface.lo.type", "LOOPBACK");
                props.put("net.interface.lo.config.ip4.status", "netIPv4StatusUnmanaged");
                props.put("net.interface.lo.config.ip6.status", "netIPv6StatusUnmanaged");
                putRole(props, lan, "EnabledLAN", "192.0.2.10", true);
                putRole(props, wan, "EnabledWAN", "198.51.100.10", false);
                putRole(props, wanB, "EnabledWAN", "203.0.113.10", false);
                config.updateConfiguration(PID, props, true);
                var read = revisions.readRevision(PID);
                var keys = java.util.List.of("net.interface." + lan + ".config.ip4.status",
                    "net.interface." + lan + ".config.nat.enabled", "net.interface." + wan + ".config.ip4.status",
                    "net.interface." + wanB + ".config.ip4.status");
                for (int attempt = 0; attempt < 30; attempt++) {
                    var values = read.configuration().getConfigurationProperties();
                    if (keys.stream().allMatch(key -> props.get(key).equals(values.get(key)))) break;
                    Thread.sleep(500);
                    read = revisions.readRevision(PID);
                }
                var actual = read.configuration().getConfigurationProperties();
                for (String key : keys) {
                    if (!props.get(key).equals(actual.get(key))) {
                        throw new IllegalStateException("ConfigurationService readback differs at " + key);
                    }
                }
                Files.writeString(fixture.resolve("role-result.txt"),
                        "ConfigurationService updated " + PID + "\nOriginal revision " + initial + "\nCurrent revision "
                                + read.revision() + "\nLAN " + lan + " automatic NAT true\nWAN " + wan + " " + wanB + "\n",
                        StandardOpenOption.CREATE_NEW, StandardOpenOption.WRITE);
            } finally {
                context.ungetService(revisionsRef);
                context.ungetService(configRef);
            }
        } catch (Exception failure) {
            try {
                Files.writeString(fixture.resolve("role-failure.txt"), failure.toString() + "\n",
                        StandardOpenOption.CREATE_NEW, StandardOpenOption.WRITE);
            } catch (Exception evidenceFailure) {
                failure.addSuppressed(evidenceFailure);
                failure.printStackTrace(System.err);
            }
        }
    }

    private static String interfaceName(String name) {
        if (name == null || !name.matches("en[a-zA-Z0-9_.-]{1,13}")) {
            throw new IllegalArgumentException("expected a pinned Ethernet device");
        }
        return name;
    }

    private static void putRole(Map<String, Object> props, String name, String status, String address, boolean nat) {
        String prefix = "net.interface." + name;
        props.put(prefix + ".type", ETHERNET);
        props.put(prefix + ".config.ip4.status", "netIPv4Status" + status);
        props.put(prefix + ".config.ip4.address", address);
        props.put(prefix + ".config.ip4.prefix", (short) 24);
        props.put(prefix + ".config.ip4.gateway", "");
        props.put(prefix + ".config.ip4.dnsServers", "");
        props.put(prefix + ".config.ip4.mtu", 0);
        props.put(prefix + ".config.ip6.status", "netIPv6StatusDisabled");
        props.put(prefix + ".config.nat.enabled", nat);
        props.put(prefix + ".config.dhcpClient4.enabled", false);
        props.put(prefix + ".config.dhcpServer4.enabled", false);
    }

    @Override
    public void stop(BundleContext context) {
    }
}
