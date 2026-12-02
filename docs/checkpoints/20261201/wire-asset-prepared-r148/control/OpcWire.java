package r148;

import java.lang.reflect.Proxy;
import java.util.Hashtable;
import java.util.concurrent.TimeUnit;

import org.eclipse.kura.asset.Asset;
import org.eclipse.kura.crypto.CryptoService;
import org.eclipse.kura.driver.Driver;
import org.osgi.framework.BundleContext;
import org.osgi.framework.Constants;
import org.osgi.service.cm.Configuration;
import org.osgi.service.cm.ConfigurationAdmin;

public final class OpcWire {
    private static final String DRIVER_PID = "r148-opc-driver";

    private static Configuration register(ConfigurationAdmin cm, String name, int port, int rank) throws Exception {
        Configuration config = cm.getFactoryConfiguration("org.eclipse.kura.driver.opcua", name, null);
        Hashtable<String, Object> properties = new Hashtable<>();
        properties.put("kura.service.pid", DRIVER_PID);
        properties.put(Constants.SERVICE_RANKING, rank);
        properties.put("endpoint.ip", "127.0.0.1");
        properties.put("endpoint.port", port);
        properties.put("server.name", "r148");
        properties.put("application.name", "Kura R148");
        properties.put("application.uri", "urn:yofc:r148:" + name);
        properties.put("security.policy", 0);
        properties.put("request.timeout", 5);
        properties.put("session.timeout", 20);
        properties.put("acknowledge.timeout", 5);
        properties.put("max.connect.retry", 1);
        config.update(properties);
        return config;
    }

    private static void drivers(BundleContext ctx, Asset asset, int expected) throws Exception {
        long end = System.nanoTime() + TimeUnit.SECONDS.toNanos(10);
        do {
            var refs = ctx.getServiceReferences(Driver.class, "(kura.service.pid=" + DRIVER_PID + ")");
            if (refs.size() == expected) {
                for (var ref : refs) {
                    if (!"org.eclipse.kura.driver.opcua.provider".equals(ref.getBundle().getSymbolicName())) {
                        throw new AssertionError("unexpected driver owner " + ref);
                    }
                }
                var winner = refs.stream().max((a, b) -> a.compareTo(b)).orElse(null);
                var expectedService = winner == null ? null : ctx.getService(winner);
                try {
                    if (asset.getClass().getMethod("getDriver").invoke(asset) == expectedService) {
                        for (var ref : refs) {
                            System.out.println("DRIVER " + ref.getProperty(Constants.SERVICE_ID) + " rank="
                                    + ref.getProperty(Constants.SERVICE_RANKING) + " " + ref.getBundle().getSymbolicName());
                        }
                        System.out.println("BOUND " + (winner == null ? "none" : winner.getProperty(Constants.SERVICE_ID)));
                        return;
                    }
                } finally {
                    if (expectedService != null) ctx.ungetService(winner);
                }
            }
            Thread.sleep(50);
        } while (System.nanoTime() < end);
        throw new AssertionError("Expected " + expected + " DS OPC UA drivers");
    }

    public static void run(BundleContext ctx) throws Exception {
        // Both loopback peers use anonymous sessions. Fail if any crypto operation is requested.
        CryptoService unusedCrypto = (CryptoService) Proxy.newProxyInstance(CryptoService.class.getClassLoader(),
                new Class<?>[] {CryptoService.class}, (proxy, method, args) -> {
                    if (method.getDeclaringClass() == Object.class) {
                        return switch (method.getName()) {
                            case "hashCode" -> System.identityHashCode(proxy);
                            case "equals" -> proxy == args[0];
                            default -> "R148 anonymous OPC UA fixture";
                        };
                    }
                    throw new AssertionError("Unexpected crypto operation " + method.getName());
                });
        var binding = ctx.registerService(CryptoService.class, unusedCrypto, null);
        var cm = ctx.getService(ctx.getServiceReference(ConfigurationAdmin.class));
        Configuration assetConfig = cm.getFactoryConfiguration("org.eclipse.kura.wire.WireAsset", "r148-opc", null);
        Hashtable<String, Object> props = new Hashtable<>();
        props.put("kura.service.pid", "r148-opc-asset");
        props.put("driver.pid", DRIVER_PID);
        String[][] channel = {{"name","sample"},{"type","READ_WRITE"},{"value.type","INTEGER"},{"enabled","true"},
                {"scaleoffset.type","DEFINED_BY_VALUE_TYPE"},{"scale","1"},{"offset","0"}};
        for (String[] pair : channel) {
            props.put("sample#+" + pair[0], pair[1]);
        }
        String[][] driverChannel = {{"node.id","sample"},
                {"node.namespace.index","2"},{"node.id.type","STRING"},{"attribute","Value"},
                {"opcua.type","DEFINED_BY_JAVA_TYPE"}};
        for (String[] pair : driverChannel) {
            props.put("sample#" + pair[0], pair[1]);
        }
        assetConfig.update(props);
        Asset asset = null;
        for (int i = 0; i < 100 && asset == null; i++) {
            var refs = ctx.getServiceReferences(Asset.class, "(kura.service.pid=r148-opc-asset)");
            if (refs.isEmpty()) {
                Thread.sleep(50);
            } else {
                asset = ctx.getService(refs.iterator().next());
            }
        }
        if (asset == null) throw new AssertionError("Missing OPC UA asset");
        try (var pipe = new Probe.Pipe(ctx, assetConfig.getPid(), "r148-opc-asset")) {
            Configuration first = register(cm, "r148-first", Integer.parseInt(System.getenv("R148_OPC_A_PORT")), 1);
            drivers(ctx, asset, 1);
            pipe.expect(14811, "opc-first-peer");
            pipe.writeAndCheckPrevious(14811, 14821);
            pipe.expect(14821, "opc-first-write-readback");
            Configuration second = register(cm, "r148-next", Integer.parseInt(System.getenv("R148_OPC_B_PORT")), 10);
            drivers(ctx, asset, 2);
            pipe.expect(14812, "opc-replacement-peer");
            pipe.writeAndCheckPrevious(14812, 14822);
            pipe.expect(14822, "opc-second-write-readback");
            first.delete();
            drivers(ctx, asset, 1);
            pipe.expect(14822, "opc-after-old-withdrawal");
            Configuration standby = register(cm, "r148-standby", Integer.parseInt(System.getenv("R148_OPC_A_PORT")), 1);
            drivers(ctx, asset, 2);
            pipe.expect(14822, "opc-lower-arrival");
            second.delete();
            drivers(ctx, asset, 1);
            pipe.expect(14821, "opc-active-withdrawal-fallback");
            standby.delete();
            drivers(ctx, asset, 0);
            pipe.write(14888);
            pipe.expectSilence();
        }
        assetConfig.delete();
        binding.unregister();
        System.out.println("PASS OPC UA final withdrawal");
    }
}
