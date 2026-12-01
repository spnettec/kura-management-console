import java.nio.file.*;
import java.util.UUID;
import org.eclipse.kura.web.server.remote.RemoteIdentityStore;

class Generate {
    public static void main(String[] cases) throws Exception {
        Path base = Path.of(System.getenv().getOrDefault("MATRIX_ROOT", "/r79"));
        for (String name : cases) {
            Path site = base.resolve("cases").resolve(name);
            Files.createDirectories(site);
            String id = UUID.randomUUID().toString();
            String gateway = base.getFileName() + "-" + name;
            var request = new RemoteIdentityStore(site.resolve("backend")).prepare(id, gateway);
            Files.writeString(site.resolve("request-id"), request.getRequestId());
            Files.copy(site.resolve("backend").resolve(id).resolve("request.pem"),
                       base.resolve("public").resolve(name + ".csr"));
        }
    }
}
