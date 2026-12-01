import java.nio.file.Path;
import org.eclipse.kura.web.server.remote.RemoteIdentityStore;
class Generate {
    public static void main(String[] args) throws Exception {
        var view = new RemoteIdentityStore(Path.of("/var/tmp/r74/backend")).prepare(args[0],"r74-history");
        System.out.println(view.getRequestId()+" "+view.getGatewayId()+" "+view.getPublicKeySha256());
    }
}
