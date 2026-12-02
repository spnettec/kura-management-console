package yofc.acceptance;

import com.google.gson.JsonObject;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.security.MessageDigest;
import java.time.Duration;
import java.util.HexFormat;
import java.util.UUID;
import org.eclipse.kura.management.bridge.LocalAgentException;
import org.eclipse.kura.management.bridge.LocalAgentService;
import org.osgi.framework.BundleActivator;
import org.osgi.framework.BundleContext;

public final class ConfirmedCoreViews implements BundleActivator {
    private static final String HEADER = "network.nm.template.confirmed";
    private static final String CHUNK = "network.nm.template.chunk";
    private static final String FIREWALL = "firewall.kura.view";

    @Override
    public void start(BundleContext context) throws Exception {
        var result = new JsonObject();
        result.addProperty("mainPid", ProcessHandle.current().pid());
        var reference = context.getServiceReference(LocalAgentService.class);
        try {
            var service = reference == null ? null : context.getService(reference);
            require(service != null && service.isConnected(), "registered bridge missing");
            String connection = service.connectionIdentity();
            require(connection != null && !connection.isBlank(), "registered connection missing");
            var empty = new JsonObject();
            String unavailable = refusal(service, connection, HEADER, empty);
            if ("OUTCOME_UNKNOWN".equals(unavailable)) {
                require(unavailable.equals(refusal(service, connection, FIREWALL, empty)),
                        "views disagree before initialization");
                result.addProperty("state", "UNINITIALIZED_REFUSED");
            } else {
                require(unavailable == null, "unexpected initial header refusal " + unavailable);
                var header = call(service, connection, HEADER, empty);
                int chunks = header.get("chunkCount").getAsInt();
                String operation = header.get("operationId").getAsString();
                String plan = header.get("planSha256").getAsString();
                String expected = header.get("templateSha256").getAsString();
                require(chunks > 0 && chunks <= 128 && expected.matches("[0-9a-f]{64}"), "template header bounds");
                require("org.eclipse.kura.net.admin.NetworkConfigurationService".equals(header.get("pid").getAsString()),
                        "unexpected template PID");
                var digest = MessageDigest.getInstance("SHA-256");
                var query = new JsonObject();
                query.addProperty("operationId", operation);
                query.addProperty("planSha256", plan);
                query.addProperty("templateSha256", expected);
                for (int index = 0; index < chunks; index++) {
                    query.addProperty("chunkIndex", index);
                    var chunk = call(service, connection, CHUNK, query);
                    require(chunk.get("chunkIndex").getAsInt() == index && chunk.get("chunkCount").getAsInt() == chunks
                            && operation.equals(chunk.get("operationId").getAsString())
                            && plan.equals(chunk.get("planSha256").getAsString()), "chunk identity");
                    digest.update(chunk.get("ciphertextChunk").getAsString().getBytes(StandardCharsets.UTF_8));
                }
                require(expected.equals(HexFormat.of().formatHex(digest.digest())), "actual ciphertext does not match receipt");
                query.addProperty("planSha256", "0".repeat(64));
                require("CONFLICT".equals(refusal(service, connection, CHUNK, query)), "wrong plan accepted");
                query.addProperty("planSha256", plan);
                query.addProperty("chunkIndex", chunks);
                require("CONFLICT".equals(refusal(service, connection, CHUNK, query)), "out of range chunk accepted");
                var view = call(service, connection, FIREWALL, empty);
                var preserved = view.getAsJsonObject("preservedSource");
                require(operation.equals(preserved.get("operationId").getAsString())
                        && plan.equals(preserved.get("planSha256").getAsString()), "firewall hold differs from template");
                require("nft.imported.confirmed.v1".equals(view.get("sourceKind").getAsString())
                        && view.get("initialized").getAsBoolean()
                        && view.get("revision").getAsInt() == 1 && !view.get("writeEnabled").getAsBoolean(),
                        "firewall projection has unexpected authority");
                require(header.equals(call(service, connection, HEADER, empty)), "template header changed");
                result.addProperty("state", "CONFIRMED_VIEWS_READ");
                result.addProperty("operationId", operation);
                result.addProperty("planSha256", plan);
                result.addProperty("templateSha256", expected);
                result.addProperty("chunkCount", chunks);
                result.addProperty("firewallRevision", view.get("revision").getAsInt());
                result.addProperty("firewallSourceDigest", view.get("sourceDigest").getAsString());
                result.addProperty("layoutSha256", preserved.get("kernelLayoutSha256").getAsString());
                result.addProperty("projectable", view.get("projectable").getAsBoolean());
                result.addProperty("writeEnabled", view.get("writeEnabled").getAsBoolean());
                result.addProperty("foreignAndMissingChunkRefused", true);
            }
            require(connection.equals(service.connectionIdentity()), "registered JVM connection changed");
        } catch (Exception error) {
            result.addProperty("state", "FAILED");
            result.addProperty("errorType", error.getClass().getSimpleName());
            result.addProperty("reason", error instanceof LocalAgentException local ? local.getCode() : error.getMessage());
        } finally {
            if (reference != null) context.ungetService(reference);
        }
        Path receipt = Path.of("/opt/eclipse/kura/log/r112", "view-" + UUID.randomUUID() + ".json");
        Files.writeString(receipt, result.toString() + "\n", StandardCharsets.UTF_8, StandardOpenOption.CREATE_NEW);
    }

    private static JsonObject call(LocalAgentService service, String connection, String method, JsonObject args) throws LocalAgentException {
        return service.requestOnConnection(connection, UUID.randomUUID().toString(), method, args, Duration.ofSeconds(5)).getAsJsonObject();
    }

    private static String refusal(LocalAgentService service, String connection, String method, JsonObject args) {
        try {
            call(service, connection, method, args);
            return null;
        } catch (LocalAgentException error) {
            return error.getCode();
        }
    }

    private static void require(boolean value, String message) {
        if (!value) throw new IllegalStateException(message);
    }

    @Override
    public void stop(BundleContext context) {}
}
