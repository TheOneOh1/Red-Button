import java.net.ServerSocket;
import java.net.Socket;
import java.io.IOException;

/**
 * MockService — A minimal Java server that binds to a port and stays alive.
 * Simulates a Spring Boot service for ISCD testing.
 *
 * Usage: java MockService <port> [service-name]
 *
 * Responds to SIGTERM gracefully (JVM shutdown hook).
 */
public class MockService {

    public static void main(String[] args) {
        if (args.length < 1) {
            System.out.println("Usage: java MockService <port> [service-name]");
            System.exit(1);
        }

        int port = Integer.parseInt(args[0]);
        String name = args.length > 1 ? args[1] : "mock-service";

        // Register shutdown hook to simulate graceful shutdown
        Runtime.getRuntime().addShutdownHook(new Thread(() -> {
            System.out.println("[" + name + "] Received shutdown signal. Cleaning up...");
            try {
                // Simulate cleanup delay (1-2 seconds)
                Thread.sleep(1500);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
            System.out.println("[" + name + "] Shutdown complete.");
        }));

        try (ServerSocket serverSocket = new ServerSocket(port)) {
            System.out.println("=".repeat(50));
            System.out.println("[" + name + "] Started on port " + port);
            System.out.println("[" + name + "] PID: " + ProcessHandle.current().pid());
            System.out.println("[" + name + "] Waiting for connections...");
            System.out.println("=".repeat(50));

            // Keep accepting connections (like a real service would)
            while (true) {
                try {
                    Socket client = serverSocket.accept();
                    System.out.println("[" + name + "] Connection from " + client.getRemoteSocketAddress());
                    // Simple HTTP response
                    String response = "HTTP/1.1 200 OK\r\n"
                        + "Content-Type: text/plain\r\n"
                        + "Connection: close\r\n"
                        + "\r\n"
                        + name + " is running on port " + port + "\n";
                    client.getOutputStream().write(response.getBytes());
                    client.close();
                } catch (IOException e) {
                    if (serverSocket.isClosed()) break;
                }
            }
        } catch (IOException e) {
            System.err.println("[" + name + "] ERROR: Could not bind to port " + port);
            System.err.println("  " + e.getMessage());
            System.exit(1);
        }
    }
}
