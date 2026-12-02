import java.nio.file.*;
import java.util.UUID;
import org.eclipse.kura.web.server.remote.RemoteIdentityStore;

public class PackagedEnrollment {
    public static void main(String[] args) throws Exception {
        Path gatewayRoot = Path.of(args[1]), pub = Path.of(args[2]);
        var store = new RemoteIdentityStore(gatewayRoot);
        if (args[0].equals("prepare")) {
            String id = UUID.randomUUID().toString();
            var prepared = store.prepare(id,args[3]);
            Files.writeString(pub.resolve("request-id"), id+"\n",StandardOpenOption.CREATE_NEW);
            Files.writeString(pub.resolve("gateway.csr"),prepared.getCsrPem(),StandardOpenOption.CREATE_NEW);
            System.out.println(args[3]+" "+id+" "+prepared.getPublicKeySha256());
        } else {
            String id = Files.readString(pub.resolve("request-id")).trim();
            var staged = store.stageCertificates(id, "https://console.invalid:18444",
                    Files.readString(pub.resolve("leaf.pem")), Files.readString(pub.resolve("issuer.pem")),
                    Files.readString(pub.resolve("server.pem")));
            if (!staged.getRequestId().equals(id) || !staged.getGatewayId().equals(args[3])) {
                throw new AssertionError("identity changed during staging");
            }
            System.out.println(args[3]+" "+id+" "+staged.getCertificateStageSha256()+" "+staged.getClientCertificateSha256());
        }
    }
}
