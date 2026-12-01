import java.nio.file.*;
import java.util.*;
import com.google.gson.*;
import org.eclipse.kura.web.server.remote.RenewalProtocol;
import org.eclipse.kura.web.shared.model.GwtRemoteIdentity;

class Verify {
    static JsonObject read(Path dir, String file) throws Exception {
        return JsonParser.parseString(Files.readString(dir.resolve(file))).getAsJsonObject();
    }
    static void require(boolean ok) { if (!ok) throw new AssertionError(); }
    public static void main(String[] args) throws Exception {
        var dir = Path.of(args[0]);
        var first = read(dir, "center-first-mtls-live.json");
        var next = read(dir, "center-renewed-mtls-live.json");
        var observed = read(dir, "gwt-renewal-original-observation.json");
        var raw = Files.readString(dir.resolve("center-original-renewal-approval.json"));
        var exported = Files.readString(dir.resolve("center-public-renewal-receipt.json"));
        var endpoint = "https://10.211.55.2:19444";
        var gateway = first.get("id").getAsString();
        var staged = new GwtRemoteIdentity();
        staged.set("requestId", observed.get("requestId").getAsString());
        staged.set("stageState", "CERTIFICATES_STAGED");
        staged.set("gatewayId", gateway);
        staged.set("endpoint", endpoint);
        staged.set("clientCertificateSha256", next.get("certificateSha256").getAsString());
        staged.set("certificateStageSha256", "c".repeat(64));
        var status = new HashMap<String,String>();
        status.putAll(Map.of("version","1","canRenew","true","remoteEnabled","false","recoveryRequired","false",
                              "legacyIdentity","false","activeRequests","0","endpoint",endpoint,"gatewayId",gateway));
        status.put("revision", UUID.randomUUID().toString());
        status.put("currentRequestId", "baa7a677-7464-44e6-9ba2-5820cb9875d2");
        status.put("currentReceiptSha256", "a".repeat(64));
        status.put("clientCertificateSha256", first.get("certificateSha256").getAsString());
        status.put("clientCertificateNotAfter","fixture");
        status.put("bindingGeneration", first.get("bindingGeneration").getAsString());
        var a = RenewalProtocol.review(raw,staged,status,"r80-review");
        var b = RenewalProtocol.review(exported,staged,status,"r80-review");
        require(a.equals(b) && a.get("requestId").equals(observed.get("requestId").getAsString()));
        require(a.get("centerOperationId").equals(JsonParser.parseString(raw).getAsJsonObject().get("operationId").getAsString()));
        require(a.get("certificateSha256").equals(next.get("certificateSha256").getAsString()));
        for (var field : List.of("remoteEnabled","bindingGeneration","gatewayId")) {
            var changed = new HashMap<>(status);
            changed.put(field, Map.of("remoteEnabled","true","bindingGeneration","2","gatewayId","r80-other").get(field));
            try { RenewalProtocol.review(exported,staged,changed,"r80-review"); throw new AssertionError(field); }
            catch (IllegalArgumentException | java.io.IOException expected) { System.out.println("refused " + field); }
        }
        System.out.println("matched original center operation " + a.get("centerOperationId") + " and gateway request " + a.get("requestId"));
    }
}
