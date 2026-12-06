package r359;

import java.io.PrintWriter;
import java.nio.file.Files;
import java.nio.file.Path;
import java.sql.Connection;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.ArrayList;
import java.util.List;

import org.eclipse.kura.db.H2DbService;
import org.osgi.framework.BundleActivator;
import org.osgi.framework.BundleContext;
import org.osgi.framework.ServiceReference;

/** R359 fixture: the only consumer of an H2DbService instance in this scene. It runs only when a trigger file
 *  names the instance; nothing happens at bundle start. */
public final class H2Probe implements BundleActivator {
    private static final Path DIR = Path.of("/opt/eclipse/kura/data/r359-probe");
    private Thread worker;

    @Override
    public void start(BundleContext context) {
        worker = Thread.ofPlatform().name("r359-h2-probe").daemon().start(() -> {
            try {
                Files.createDirectories(DIR);
                while (true) {
                    boolean worked = false;
                    try (var stream = Files.list(DIR)) {
                        for (Path request : (Iterable<Path>) stream.filter(p -> p.getFileName().toString().endsWith(".request"))::iterator) {
                            worked = true;
                            String label = request.getFileName().toString().replaceFirst("\\.request$", "");
                            Path passed = DIR.resolve(label + ".passed");
                            Path failed = DIR.resolve(label + ".failed");
                            if (Files.exists(passed) || Files.exists(failed)) {
                                continue;
                            }
                            try {
                                String[] parts = Files.readString(request).strip().split("\\s+");
                                if (parts.length != 2 || !parts[0].matches("[A-Za-z0-9_-]+")) {
                                    throw new IllegalArgumentException("expected '<instance pid> <exercise|activate>'");
                                }
                                String result = exercise(context, parts[0], parts[1]);
                                Files.writeString(passed, result);
                            } catch (Exception failure) {
                                try (var report = new PrintWriter(Files.newBufferedWriter(failed))) {
                                    failure.printStackTrace(report);
                                }
                            }
                        }
                    }
                    if (!worked) {
                        Thread.sleep(200);
                    }
                }
            } catch (InterruptedException stopped) {
                Thread.currentThread().interrupt();
            } catch (Exception failure) {
                failure.printStackTrace();
            }
        });
    }

    @Override
    public void stop(BundleContext context) throws InterruptedException {
        worker.interrupt();
        worker.join(3000);
    }

    private static String exercise(BundleContext context, String pid, String operation) throws Exception {
        ServiceReference<H2DbService> reference = null;
        for (int attempt = 0; attempt < 300 && reference == null; attempt++) {
            var found = context.getServiceReferences(H2DbService.class, "(kura.service.pid=" + pid + ")");
            reference = found == null || found.isEmpty() ? null : found.iterator().next();
            if (reference == null) {
                Thread.sleep(200);
            }
        }
        if (reference == null) {
            throw new IllegalStateException("No H2DbService with kura.service.pid=" + pid);
        }
        String provider = reference.getBundle().getSymbolicName();
        H2DbService db = context.getService(reference);
        StringBuilder out = new StringBuilder("provider bundle: ").append(provider).append("; operation: ").append(operation).append('\n');
        try {
            if (operation.equals("exercise") || operation.equals("read")) {
                final boolean insert = operation.equals("exercise");
                List<String> rows = db.withConnection((Connection connection) -> {
                    try (Statement statement = connection.createStatement()) {
                        statement.execute("CREATE TABLE IF NOT EXISTS R359_INPROC(ID INT PRIMARY KEY, NOTE VARCHAR(64))");
                        if (insert) {
                            statement.execute("INSERT INTO R359_INPROC VALUES (2, 'written inside the JVM via H2DbService')");
                        }
                    }
                    List<String> found = new ArrayList<>();
                    try (Statement statement = connection.createStatement(); ResultSet set = statement.executeQuery("SELECT ID, NOTE FROM R359_INPROC ORDER BY ID")) {
                        while (set.next()) {
                            found.add(set.getInt(1) + "|" + set.getString(2));
                        }
                    }
                    return found;
                });
                for (String row : rows) {
                    out.append("row: ").append(row).append('\n');
                }
            } else if (!operation.equals("activate")) {
                throw new IllegalArgumentException("unknown operation " + operation);
            }
        } finally {
            context.ungetService(reference);
        }
        return out.toString();
    }
}
