package r148;

import java.util.Dictionary;
import java.util.Hashtable;
import java.util.List;
import java.util.Map;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.function.BooleanSupplier;
import org.eclipse.kura.asset.Asset;
import org.eclipse.kura.channel.ChannelFlag;
import org.eclipse.kura.channel.ChannelRecord;
import org.eclipse.kura.channel.ChannelStatus;
import org.eclipse.kura.driver.ChannelDescriptor;
import org.eclipse.kura.driver.Driver;
import org.eclipse.kura.driver.PreparedRead;
import org.eclipse.kura.type.TypedValues;
import org.eclipse.kura.wire.WireEnvelope;
import org.eclipse.kura.wire.WireRecord;
import org.osgi.framework.BundleContext;
import org.osgi.framework.Constants;
import org.osgi.framework.ServiceRegistration;
import org.osgi.service.cm.ConfigurationAdmin;
import org.osgi.service.wireadmin.Consumer;
import org.osgi.service.wireadmin.Producer;
import org.osgi.service.wireadmin.Wire;
import org.osgi.service.wireadmin.WireAdmin;
import org.osgi.service.wireadmin.WireConstants;

public class Probe {
    private static final String ASSET = "r148-asset";
    private static final String DRIVER = "r148-driver";

    private static class TestDriver implements Driver {
        final int value;
        final boolean optimized;
        final AtomicInteger prepared = new AtomicInteger();
        final AtomicInteger executed = new AtomicInteger();
        final AtomicInteger released = new AtomicInteger();
        final AtomicInteger ordinary = new AtomicInteger();
        final AtomicInteger invalid = new AtomicInteger();

        TestDriver(int value, boolean optimized) {
            this.value = value;
            this.optimized = optimized;
        }

        public void connect() { }
        public void disconnect() { }
        public ChannelDescriptor getChannelDescriptor() { return null; }
        public void write(List<ChannelRecord> records) { throw new AssertionError("unexpected write"); }
        public void read(List<ChannelRecord> records) {
            ordinary.incrementAndGet();
            fill(records);
        }
        private void fill(List<ChannelRecord> records) {
            for (var record : records) {
                record.setValue(TypedValues.newIntegerValue(value));
                record.setChannelStatus(new ChannelStatus(ChannelFlag.SUCCESS));
                record.setTimestamp(System.currentTimeMillis());
            }
        }
        public PreparedRead prepareRead(List<ChannelRecord> records) {
            prepared.incrementAndGet();
            if (!optimized) return null;
            return new PreparedRead() {
                private final AtomicBoolean closed = new AtomicBoolean();
                public List<ChannelRecord> getChannelRecords() { return records; }
                public List<ChannelRecord> execute() {
                    if (closed.get()) {
                        invalid.incrementAndGet();
                        throw new AssertionError("executed released handle");
                    }
                    executed.incrementAndGet();
                    fill(records);
                    return records;
                }
                public void close() {
                    if (!closed.compareAndSet(false, true)) invalid.incrementAndGet();
                    released.incrementAndGet();
                }
            };
        }
        void counts(int prepare, int execute, int release, int read) {
            var counts = List.of(prepared.get(),executed.get(),released.get(),ordinary.get(),invalid.get());
            if (!counts.equals(List.of(prepare,execute,release,read,0))) throw new AssertionError(value+" "+counts);
            System.out.println("COUNTS " + value + " prepare/execute/close/ordinary/invalid " + counts);
        }
    }

    private static ServiceRegistration<Driver> register(BundleContext ctx, TestDriver driver, int rank) {
        return ctx.registerService(Driver.class, driver,
                new Hashtable<>(Map.of("kura.service.pid", DRIVER, Constants.SERVICE_RANKING, rank)));
    }
    static void await(String description, BooleanSupplier ready) throws Exception {
        long end = System.nanoTime() + TimeUnit.SECONDS.toNanos(10);
        while (!ready.getAsBoolean() && System.nanoTime() < end) Thread.sleep(20);
        if (!ready.getAsBoolean()) throw new AssertionError("timed out: "+description);
    }
    private static Dictionary<String,Object> endpoint(String pid, String flavorKey) {
        var props = new Hashtable<String,Object>();
        props.put(Constants.SERVICE_PID, pid);
        props.put(flavorKey, new Class<?>[]{WireEnvelope.class});
        return props;
    }

    private static void pulse(Wire input) {
        input.update(new WireEnvelope("r148-source", List.of()));
    }
    private static void received(LinkedBlockingQueue<WireEnvelope> output, String emitter, String assetName,
            int wanted, String phase) throws Exception {
        var message = output.poll(3, TimeUnit.SECONDS);
        if (message == null || !emitter.equals(message.getEmitterPid()) || message.getRecords().size() != 1)
            throw new AssertionError("wrong output: "+phase+" "+message);
        var values = message.getRecords().get(0).getProperties();
        var sample = values.get("sample");
        if (sample == null || !Integer.valueOf(wanted).equals(sample.getValue()) || values.containsKey("assetError")
                || !assetName.equals(values.get("assetName").getValue()))
            throw new AssertionError(phase + " " + values);
        System.out.println("WIRE_OUTPUT "+phase+" "+message.getEmitterPid()+" "+sample.getValue());
    }
    public static void run(BundleContext ctx) throws Exception {
        var cm = ctx.getService(ctx.getServiceReference(ConfigurationAdmin.class));
        var config = cm.getFactoryConfiguration("org.eclipse.kura.wire.WireAsset","r148",null);
        var properties = new Hashtable<String,Object>();
        properties.put("kura.service.pid",ASSET);
        properties.put("driver.pid",DRIVER);
        Map.of("name","sample","type","READ","value.type","INTEGER","enabled","true",
                "scaleoffset.type","DEFINED_BY_VALUE_TYPE","scale","1","offset","0")
                .forEach((k,v) -> properties.put("sample#+"+k,v));
        config.update(properties);
        var filter = "(kura.service.pid="+ASSET+")";
        Asset asset = null;
        String pid = null;
        for (int i=0; i<200 && asset==null; i++) {
            var refs = ctx.getServiceReferences(Asset.class, filter);
            if (!refs.isEmpty()) {
                var ref = refs.iterator().next();
                asset = ctx.getService(ref);
                pid = (String) ref.getProperty(Constants.SERVICE_PID);
            }
            if (asset == null) Thread.sleep(50);
        }
        if (asset == null) throw new AssertionError("WireAsset did not activate");
        System.out.println("ASSET "+asset.getClass().getName()+" "+pid);
        var preparedEmit = asset.getClass().getDeclaredField("preparedEmit");
        preparedEmit.setAccessible(true);
        try (var pipe = new Pipe(ctx, pid, ASSET)) {
            var a = new TestDriver(14801,true);
            var b = new TestDriver(14802,false);
            var c = new TestDriver(14803,true);
            var old = register(ctx,a,1);
            await("first prepared read",() -> a.prepared.get()==1);
            pipe.expect(14801,"first-prepared");
            if (preparedEmit.get(asset)==null) throw new AssertionError("first emitter missing");
            var standby = register(ctx,b,10);
            await("first close and plain fallback",() -> a.released.get()==1 && b.prepared.get()==1);
            pipe.expect(14802,"replace-with-ordinary");
            if (preparedEmit.get(asset)!=null) throw new AssertionError("released prepared emitter retained");
            old.unregister();
            pipe.expect(14802,"old-withdrawal");
            var selected = register(ctx,c,20);
            await("new prepared read",() -> c.prepared.get()==1);
            pipe.expect(14803,"second-prepared");
            selected.unregister();
            await("second close and reselection",() -> c.released.get()==1 && b.prepared.get()==2);
            pipe.expect(14802,"fallback-to-ordinary");
            standby.unregister();
            pipe.expectSilence();
            var finalDriver=register(ctx,a,1);
            await("new handle on re-registration",() -> a.prepared.get()==2);
            pipe.expect(14801,"new-registration");
            config.delete();
            await("component deactivation closed handle",() -> a.released.get()==2);
            finalDriver.unregister();
            a.counts(2,2,2,0);
            b.counts(2,0,0,3);
            c.counts(1,1,1,0);
        }
        System.out.println("PASS two WireAdmin connections and prepared handle lifecycle");
    }

    static final class Pipe implements AutoCloseable {
        private final WireAdmin admin;
        private final Wire incoming;
        private final Wire outgoing;
        private final String emitter;
        private final String assetName;
        private final ServiceRegistration<Producer> source;
        private final ServiceRegistration<Consumer> sink;
        private final LinkedBlockingQueue<WireEnvelope> output = new LinkedBlockingQueue<>();

        Pipe(BundleContext ctx, String pid, String assetName) throws Exception {
            this.emitter = pid;
            this.assetName = assetName;
            this.admin = ctx.getService(ctx.getServiceReference(WireAdmin.class));
            this.source = ctx.registerService(Producer.class,new Producer() {
                public Object polled(Wire wire) { return null; }
                public void consumersConnected(Wire[] wires) { }
            },endpoint("r148-source", WireConstants.WIREADMIN_PRODUCER_FLAVORS));
            this.sink = ctx.registerService(Consumer.class,new Consumer() {
                public void updated(Wire wire,Object value) { output.add((WireEnvelope)value); }
                public void producersConnected(Wire[] wires) { }
            },endpoint("r148-sink", WireConstants.WIREADMIN_CONSUMER_FLAVORS));
            Dictionary<String,Object> ports = new Hashtable<>(Map.of("emitter.port",0,"receiver.port",0));
            this.incoming = admin.createWire("r148-source",pid,ports);
            this.outgoing = admin.createWire(pid,"r148-sink",ports);
            await("both registered WireAdmin connections",() -> incoming.isConnected() && outgoing.isConnected());
        }

        void expect(int value, String phase) throws Exception {
            if (!output.isEmpty()) throw new AssertionError("unsolicited envelope");
            pulse(incoming);
            received(output, emitter, assetName, value, phase);
        }

        void write(int value) {
            var record = new WireRecord(Map.of("sample", TypedValues.newIntegerValue(value)));
            incoming.update(new WireEnvelope("r148-source", List.of(record)));
        }

        void writeAndCheckPrevious(int previous, int value) throws Exception {
            if (!output.isEmpty()) throw new AssertionError("unsolicited envelope before write");
            write(value);
            received(output, emitter, assetName, previous, "sample-before-write-"+value);
        }

        void expectSilence() throws Exception {
            pulse(incoming);
            if (output.poll(400,TimeUnit.MILLISECONDS) != null) throw new AssertionError("stale output after final removal");
            System.out.println("NO_OUTPUT after-final-withdrawal");
        }

        public void close() {
            admin.deleteWire(incoming);
            admin.deleteWire(outgoing);
            sink.unregister();
            source.unregister();
        }
    }
}
