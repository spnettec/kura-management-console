import java.nio.file.*;
import java.util.*;
import com.google.gson.*;
import org.eclipse.kura.web.server.remote.RenewalProtocol;
import org.eclipse.kura.web.shared.model.GwtRemoteIdentity;

class Review {
    static JsonObject read(Path dir, String file) throws Exception {
        return JsonParser.parseString(Files.readString(dir.resolve(file))).getAsJsonObject();
    }

    static void require(boolean condition, String description) {
        if (!condition) throw new AssertionError(description);
    }

    public static void main(String[] args) throws Exception {
        var dir = Path.of(args[0]);
        var requests = Files.readAllLines(dir.resolve("gateway-requests.txt"));
        for (int index : List.of(0, 2)) {
            var name = requests.get(index).split(" ")[1];
            var initial = requests.get(index).split(" ")[0];
            var pending = requests.get(index + 1).split(" ")[0];
            var gateway = read(dir, name + "-registration.json");
            var historical = Files.readString(dir.resolve(name + "-historical-receipt.json"));
            var current = Files.readString(dir.resolve(name + "-current-receipt.json"));
            var receipt = JsonParser.parseString(current).getAsJsonObject();
            var endpoint = "https://localhost:28944";

            var staged = new GwtRemoteIdentity();
            staged.set("requestId", pending);
            staged.set("stageState", "CERTIFICATES_STAGED");
            staged.set("gatewayId", name);
            staged.set("endpoint", endpoint);
            staged.set("clientCertificateSha256", receipt.get("certificateSha256").getAsString());
            staged.set("certificateStageSha256", "c".repeat(64));

            var state = new HashMap<>(Map.of("version","1", "canRenew","true","remoteEnabled","false",
                "recoveryRequired","false","legacyIdentity","false","activeRequests","0",
                "endpoint",endpoint,"gatewayId",name));
            state.put("revision", UUID.randomUUID().toString());
            state.put("currentRequestId", initial);
            state.put("currentReceiptSha256", "a".repeat(64));
            state.put("clientCertificateSha256", gateway.get("certificateSha256").getAsString());
            state.put("clientCertificateNotAfter","fixture");
            state.put("bindingGeneration","1");

            var oldReview = RenewalProtocol.review(historical,staged,state,"r89-review");
            var readReview = RenewalProtocol.review(current,staged,state,"r89-review");
            require(oldReview.equals(readReview),"the two console versions differ");
            require(readReview.get("centerOperationId").equals(receipt.get("operationId").getAsString()),"lost receipt ID");
            require(readReview.get("requestId").equals(pending),"lost CSR ID");
            require(readReview.get("certificateSha256").equals(receipt.get("certificateSha256").getAsString()),"certificate fingerprint changed");
            var other = index == 0 ? "r89-edge-b" : "r89-edge-a";
            var wrong = Files.readString(dir.resolve(other + "-current-receipt.json"));
            try {
                RenewalProtocol.review(wrong,staged,state,"r89-review");
                throw new AssertionError("accepted another gateway's receipt");
            } catch (IllegalArgumentException | java.io.IOException expected) {
                System.out.println(name + " verified original " + readReview.get("centerOperationId") + " and rejected cross-gateway receipt");
            }
        }
    }
}
