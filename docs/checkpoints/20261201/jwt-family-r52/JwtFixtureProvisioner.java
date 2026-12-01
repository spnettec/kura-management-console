/* SPDX-License-Identifier: EPL-2.0 */
package org.yofc.kura.r52;

import java.io.PrintWriter;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.time.Duration;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;

import org.eclipse.kura.configuration.ConfigurationService;
import org.eclipse.kura.configuration.Password;
import org.eclipse.kura.identity.AssignedPermissions;
import org.eclipse.kura.identity.IdentityConfiguration;
import org.eclipse.kura.identity.IdentityService;
import org.eclipse.kura.identity.PasswordConfiguration;
import org.eclipse.kura.security.keystore.KeystoreService;
import org.eclipse.kura.security.token.TokenIssuingService;
import org.eclipse.kura.security.token.TokenVerificationService;
import org.osgi.framework.BundleActivator;
import org.osgi.framework.BundleContext;

public final class JwtFixtureProvisioner implements BundleActivator {

    private static final Path WORK = Path.of("/opt/eclipse/kura/data/r52-jwt-family");
    private static final String KEY_FACTORY = "org.eclipse.kura.core.keystore.FilesystemKeystoreServiceImpl";
    private static final String KEY_PID = "fixture.r52.jwt-keystore";
    private static final String ISSUER_PID = "org.eclipse.kura.core.token.jwt.issuer.JwtIssuingService";
    private static final String VERIFIER_PID = "org.eclipse.kura.core.token.jwt.verifier.JwtVerificationService";
    private static final String REST_PID = "org.eclipse.kura.internal.rest.provider.RestService";
    private static final String ALIAS = "r52-jwt-signing-key";
    private static final String ISSUER = "yofc-standalone-jwt-r52";
    private static final String OPERATOR = "r52.operator";
    private static final String RETIRED = "r52.retire_control";
    private static final Duration WAIT = Duration.ofSeconds(45);
    private Thread worker;

    @Override
    public void start(BundleContext context) {
        worker = Thread.ofPlatform().name("r52-jwt-fixture").daemon().start(() -> execute(context));
    }

    @Override
    public void stop(BundleContext context) {
        worker.interrupt();
    }

    private static void execute(BundleContext context) {
        Path initialRecord = WORK.resolve("provisioned");
        try {
            var config = service(context, ConfigurationService.class, null);
            var identities = service(context, IdentityService.class, null);
            String marker;
            final boolean initial = !Files.exists(initialRecord);
            if (initial) {
                Path dispatched = WORK.resolve("provision-dispatched");
                if (Files.exists(dispatched)) {
                    check(Files.isRegularFile(WORK.resolve("provision-resume-authorized")), "explicit restart after identity validation");
                    var existing = service(context, KeystoreService.class, filter(KEY_PID));
                    check(existing.getKeyStore().isKeyEntry(ALIAS), "reopen original signing key");
                    check(ISSUER.equals(config.getComponentConfiguration(ISSUER_PID).getConfigurationProperties().get("issuer")),
                            "same issuer after attempted provisioning");
                    check(ALIAS.equals(config.getComponentConfiguration(VERIFIER_PID).getConfigurationProperties().get("verification.key.aliases")),
                            "same verification alias after attempted provisioning");
                    check(!Boolean.TRUE.equals(config.getComponentConfiguration(REST_PID).getConfigurationProperties().get("auth.jwt.enabled")),
                            "original REST JWT setup still pending");
                    check(identities.getIdentityConfiguration("r52-operator", Set.of()).isEmpty()
                            && identities.getIdentityConfiguration("r52-retire-control", Set.of()).isEmpty(),
                            "invalid fixture identity names were never created");
                } else {
                    Files.writeString(dispatched, "R52 fixture only\n");
                    config.createFactoryConfiguration(KEY_FACTORY, KEY_PID,
                            Map.of("keystore.path", WORK.resolve("signing.p12").toString(),
                                    "keystore.password", new Password(secret("keystore-pass")),
                                    "randomize.password", false, "crl.management.enabled", false), true);
                    var keys = service(context, KeystoreService.class, filter(KEY_PID));
                    check(!keys.getKeyStore().containsAlias(ALIAS), "new JWT fixture alias");
                    keys.createKeyPair(ALIAS, "RSA", 3072, "SHA256withRSA", "CN=YOFC R52 JWT fixture");
                    update(config, ISSUER_PID, Map.of("KeystoreService.target", filter(KEY_PID), "issuer", ISSUER,
                            "signing.key.alias", ALIAS, "maximum.lifetime.seconds", 3600));
                    update(config, VERIFIER_PID, Map.of("KeystoreService.target", filter(KEY_PID), "trusted.issuers", ISSUER,
                            "verification.key.aliases", ALIAS, "clock.skew.seconds", 2, "require.valid.certificate", true));
                }
                await(() -> identities.getPermissions().stream().anyMatch(p -> p.getName().equals("rest.inventory")),
                        WAIT, "actual inventory REST permission");
                createIdentity(identities, OPERATOR, "operator-pass");
                createIdentity(identities, RETIRED, "retirement-pass");
                update(config, REST_PID, Map.of("auth.jwt.enabled", true, "auth.basic.enabled", true,
                        "auth.jwt.access.token.duration", 180, "auth.jwt.refresh.token.duration", 1800,
                        "auth.jwt.used.refresh.token.retention", 300, "TokenIssuingService.target", filter(ISSUER_PID),
                        "TokenVerificationService.target", filter(VERIFIER_PID)));
                marker = "seed";
            } else {
                marker = "cold";
                for (String identity : List.of(OPERATOR, RETIRED)) {
                    check(identities.getIdentityConfiguration(identity, Set.of()).isPresent(), "identity persisted " + identity);
                }
            }
            var keys = service(context, KeystoreService.class, filter(KEY_PID));
            var issuer = service(context, TokenIssuingService.class, filter(ISSUER_PID));
            var verifier = service(context, TokenVerificationService.class, filter(VERIFIER_PID));
            var certificate = keys.getKeyStore().getCertificate(ALIAS);
            check(certificate != null, "test certificate exists");
            String fingerprint = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(certificate.getEncoded()));
            check(Boolean.TRUE.equals(config.getComponentConfiguration(REST_PID).getConfigurationProperties()
                    .get("auth.jwt.enabled")), "actual REST JWT configuration");
            if (initial) {
                Files.writeString(initialRecord, fingerprint + "\n");
            } else {
                check(Files.readString(initialRecord).strip().equals(fingerprint), "the original JWT certificate persisted");
            }
            Files.writeString(WORK.resolve("ready-" + marker), String.join("\n",
                    "phase=" + marker, "certificate.sha256=" + fingerprint, "jwt.keystore=" + KEY_PID,
                    "issuer=" + issuer.getClass().getName(), "verifier=" + verifier.getClass().getName()) + "\n");

            if (initial) {
                await(() -> Files.exists(WORK.resolve("request-retire")), Duration.ofHours(2), "retirement command");
                check(!Files.exists(WORK.resolve("retirement-dispatched")), "one retirement request");
                Files.writeString(WORK.resolve("retirement-dispatched"), RETIRED + "\n");
                check(identities.deleteIdentity(RETIRED), "remove the designated fixture identity");
                check(identities.getIdentityConfiguration(RETIRED, Set.of()).isEmpty(), "fixture identity absent");
                Files.writeString(WORK.resolve("retired"), RETIRED + "\n");

                await(() -> Files.exists(WORK.resolve("request-recreate")), Duration.ofHours(2), "recreation command");
                check(!Files.exists(WORK.resolve("recreation-dispatched")), "one recreation request");
                Files.writeString(WORK.resolve("recreation-dispatched"), RETIRED + "\n");
                createIdentity(identities, RETIRED, "retirement-pass");
                Files.writeString(WORK.resolve("recreated"), RETIRED + "\n");
            }
        } catch (InterruptedException stopped) {
            Thread.currentThread().interrupt();
        } catch (Throwable failure) {
            try (var writer = new PrintWriter(Files.newBufferedWriter(WORK.resolve("failure")))) {
                failure.printStackTrace(writer);
            } catch (Exception ignored) {
                // A missing marker fails the test without emitting credentials.
            }
        }
    }

    private static void createIdentity(IdentityService identities, String name, String secretFile) throws Exception {
        check(identities.createIdentity(name), "create one fixture identity " + name);
        var inventory = identities.getPermissions().stream().filter(p -> p.getName().equals("rest.inventory"))
                .findFirst().orElseThrow();
        var password = new PasswordConfiguration(false, true, Optional.of(secret(secretFile).toCharArray()),
                Optional.empty());
        identities.updateIdentityConfiguration(new IdentityConfiguration(name,
                List.of(password, new AssignedPermissions(Set.of(inventory)))));
        identities.checkPassword(name, secret(secretFile).toCharArray());
    }

    private static String secret(String file) throws Exception {
        return Files.readString(WORK.resolve(file)).strip();
    }

    private static void update(ConfigurationService config, String pid, Map<String, Object> changes) throws Exception {
        var properties = new HashMap<>(config.getComponentConfiguration(pid).getConfigurationProperties());
        properties.putAll(changes);
        config.updateConfiguration(pid, properties, true);
    }

    private static String filter(String pid) {
        return "(kura.service.pid=" + pid + ")";
    }

    private static <T> T service(BundleContext context, Class<T> api, String filter) throws Exception {
        long deadline = System.nanoTime() + WAIT.toNanos();
        do {
            for (var reference : context.getServiceReferences(api, filter)) {
                T service = context.getService(reference);
                if (service != null) {
                    return service;
                }
            }
            Thread.sleep(100);
        } while (System.nanoTime() < deadline);
        throw new AssertionError("Missing service " + api.getName() + " " + filter);
    }

    private static void await(java.util.concurrent.Callable<Boolean> condition, Duration timeout, String label)
            throws Exception {
        long deadline = System.nanoTime() + timeout.toNanos();
        do {
            if (condition.call()) {
                return;
            }
            Thread.sleep(100);
        } while (System.nanoTime() < deadline);
        throw new AssertionError("Timed out waiting for " + label);
    }

    private static void check(boolean condition, String label) {
        if (!condition) {
            throw new AssertionError(label);
        }
    }
}
