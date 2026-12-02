package r147;
import java.util.*;
import org.osgi.framework.*;
import org.osgi.service.cm.*;
import org.eclipse.kura.asset.Asset;
import org.eclipse.kura.driver.*;
import org.eclipse.kura.channel.*;
import org.eclipse.kura.type.TypedValues;

public class Probe {
    static final String pid="r147*driver(\\)";
    static class Source implements Driver {
        final int value; int reads;
        Source(int value){this.value=value;}
        public void connect(){} public void disconnect(){}
        public ChannelDescriptor getChannelDescriptor(){return null;}
        public PreparedRead prepareRead(List<ChannelRecord> records){return null;}
        public void write(List<ChannelRecord> records){throw new UnsupportedOperationException();}
        public void read(List<ChannelRecord> records){reads++;for(var r:records){
            r.setValue(TypedValues.newIntegerValue(value));r.setChannelStatus(new ChannelStatus(ChannelFlag.SUCCESS));
            r.setTimestamp(System.currentTimeMillis());
        }}
    }
    static Dictionary<String,Object> props(String id,int rank){
        var p=new Hashtable<String,Object>();p.put("kura.service.pid",id);p.put(Constants.SERVICE_RANKING,rank);return p;
    }
    static void expect(Asset a,int expected,String phase)throws Exception {
        var record=a.read(Set.of("sample")).get(0);
        var got=record.getValue();
        if(got==null || !Integer.valueOf(expected).equals(got.getValue())
                || record.getChannelStatus().getChannelFlag() != ChannelFlag.SUCCESS) {
            var status = record.getChannelStatus();
            throw new AssertionError(phase+" expected "+expected+" got "+got+" "+status.getChannelFlag()
                    +" "+status.getExceptionMessage()+" config="+record.getChannelConfig(), status.getException());
        }
        System.out.println("READ "+phase+" "+got.getValue());
    }
    static void absent(Asset a)throws Exception {
        try {a.read(Set.of("sample"));}
        catch(org.eclipse.kura.KuraException e){if(e.getMessage().contains("Driver not attached"))return;throw e;}
        throw new AssertionError("removed driver still received reads");
    }
    public static void run(BundleContext ctx)throws Exception {
        var ref=ctx.getServiceReference(ConfigurationAdmin.class);
        if(ref==null)throw new AssertionError("ConfigurationAdmin missing");
        var cm=ctx.getService(ref);
        var cfg=cm.getFactoryConfiguration("org.eclipse.kura.asset","r147",null);
        var properties=new Hashtable<String,Object>();
        properties.put("kura.service.pid","r147-asset");properties.put("driver.pid",pid);
        for(var e:Map.of("name","sample","type","READ","value.type","INTEGER","enabled","true","scaleoffset.type","DEFINED_BY_VALUE_TYPE","scale","1","offset","0").entrySet())
            properties.put("sample#+"+e.getKey(),e.getValue());
        cfg.setBundleLocation(null);cfg.update(properties);
        Asset target=null;
        for(int i=0;i<150 && target==null;i++){
            var services=ctx.getServiceReferences(Asset.class,"(kura.service.pid=r147-asset)");
            if(!services.isEmpty())target=ctx.getService(services.iterator().next());
            else Thread.sleep(100);
        }
        if(target==null)throw new AssertionError("DS Asset configuration not active");
        System.out.println("ASSET "+target.getClass().getName()+" "+cfg.getPid());
        absent(target);
        var unrelated = new Source(9999);
        var other = ctx.registerService(Driver.class, unrelated, props("r147-other",100));
        var missing = ctx.registerService(Driver.class, unrelated, null);
        absent(target);
        var first=new Source(1471);var next=new Source(1472);
        var old=ctx.registerService(Driver.class,first,props(pid,0));
        expect(target,1471,"first");
        var current=ctx.registerService(Driver.class,next,props(pid,10));
        expect(target,1472,"replacement");
        old.unregister();
        expect(target,1472,"after-old-withdrawal");
        if(first.reads!=1 || next.reads!=2) throw new AssertionError("wrong serving driver");
        var standby = new Source(1473);
        var backup = ctx.registerService(Driver.class, standby, props(pid,1));
        expect(target,1472,"lower-ranking-arrival");
        backup.setProperties(props(pid,11));
        expect(target,1473,"promoted-backup");
        backup.setProperties(props(pid,10));
        expect(target,1472,"tie-older-id");
        current.setProperties(props("r147-away",10));
        expect(target,1473,"active-pid-left");
        current.setProperties(props(pid,12));
        expect(target,1472,"active-pid-returned");
        current.unregister();
        expect(target,1473,"active-withdrawal-fallback");
        backup.unregister();absent(target);
        other.unregister();
        missing.unregister();
        if (unrelated.reads != 0 || first.reads != 1 || standby.reads != 3 || next.reads != 5)
            throw new AssertionError("wrong provider read counts");
        cfg.delete();System.out.println("PASS final withdrawal");
    }
}
