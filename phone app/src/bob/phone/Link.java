package bob.phone;

import java.io.*;
import java.net.*;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.*;
import java.util.*;
import java.util.concurrent.*;
import javax.crypto.*;
import javax.crypto.spec.*;

/** The encrypted call to Smooth on the PC. Nothing in here needs Android, so it is tested on the PC. */
public final class Link implements Closeable {
    static final int PORT = 47623;
    private static final int LONGEST = 2 << 20;

    private final byte[] secret;
    private Socket call;
    private DataInputStream in;
    private SecretKeySpec key;
    private long said, heard, last;

    public Link(byte[] secret) {
        this.secret = secret;
    }

    /** The secret that is made from the code in Bob's window, or null if this cannot be a code. */
    public static byte[] secret(String code) {
        String plain = code.toUpperCase(Locale.ROOT).replaceAll("[^A-Z0-9]", "");
        if (plain.length() != 16) return null;
        try {
            return MessageDigest.getInstance("SHA-256").digest(("bob phone 1 " + plain).getBytes(StandardCharsets.UTF_8));
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException(e);
        }
    }

    /** What is in the QR code: {code, address}. Null if it is not from Bob. Other words around it do not matter. */
    public static String[] ticket(String text) {
        java.util.regex.Matcher m = java.util.regex.Pattern.compile("BOB:([A-Z0-9]{16})/(\\d{1,3}(?:\\.\\d{1,3}){3})?").matcher(text);
        return m.find() ? new String[] {m.group(1), m.group(2) == null ? "" : m.group(2)} : null;
    }

    /** Swaps the code for a secret that only this phone and the PC know. The code is worth nothing after that. */
    public static byte[] pair(byte[] code, String host) throws IOException {
        try (Link link = new Link(code)) {
            java.util.regex.Matcher m = java.util.regex.Pattern.compile("\"secret\":\"([0-9a-f]{64})\"").matcher(link.ask(host, "pair"));
            if (!m.find()) return null;
            byte[] secret = new byte[32];
            for (int i = 0; i < 32; i++) secret[i] = (byte) Integer.parseInt(m.group(1).substring(2 * i, 2 * i + 2), 16);
            return secret;
        }
    }

    /** Ask for one thing. It is never sent twice: after a mistake nobody knows whether it was done. */
    public synchronized String ask(String host, String question) throws IOException {
        // Smooth hangs up after a while, and the phone may not have noticed
        if (call == null || System.currentTimeMillis() - last > 45_000) open(host);
        try {
            send(question);
            String answer = receive();
            last = System.currentTimeMillis();
            return answer;
        } catch (IOException | RuntimeException e) {
            close();
            throw e;
        }
    }

    private void open(String host) throws IOException {
        close();
        Socket s = new Socket();
        try {
            s.connect(new InetSocketAddress(host, PORT), 3000);
            s.setTcpNoDelay(true);
            s.setSoTimeout(5000);
            in = new DataInputStream(new BufferedInputStream(s.getInputStream()));
            byte[] hello = new byte[4], theirs = new byte[16], mine = new byte[16];
            in.readFully(hello);
            in.readFully(theirs);
            if (!"BOB1".equals(new String(hello, StandardCharsets.US_ASCII))) throw new IOException("That is not Bob");
            new SecureRandom().nextBytes(mine);
            s.getOutputStream().write(join(Arrays.copyOf(hash("who".getBytes(StandardCharsets.US_ASCII)), 4), mine));
            key = new SecretKeySpec(hash(join("call".getBytes(StandardCharsets.US_ASCII), theirs, mine)), "AES");
            s.setSoTimeout(85_000); // Bob may have to wake up first
            said = heard = 0;
            call = s;
        } catch (IOException | RuntimeException e) {
            s.close();
            throw e;
        }
    }

    private void send(String text) throws IOException {
        byte[] sealed = seal(Cipher.ENCRYPT_MODE, 0, said++, text.getBytes(StandardCharsets.UTF_8));
        call.getOutputStream().write(join(ByteBuffer.allocate(4).putInt(sealed.length).array(), sealed));
    }

    private String receive() throws IOException {
        int size = in.readInt();
        if (size < 16 || size > LONGEST) throw new IOException("Not understood");
        byte[] b = new byte[size];
        in.readFully(b);
        return new String(seal(Cipher.DECRYPT_MODE, 1, heard++, b), StandardCharsets.UTF_8);
    }

    private byte[] seal(int mode, int way, long count, byte[] b) throws IOException {
        try {
            Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
            c.init(mode, key, new GCMParameterSpec(128, ByteBuffer.allocate(12).putInt(way << 24).putLong(count).array()));
            return c.doFinal(b);
        } catch (GeneralSecurityException e) {
            throw new IOException("Not from Bob", e);
        }
    }

    private byte[] hash(byte[] what) {
        try {
            Mac m = Mac.getInstance("HmacSHA256");
            m.init(new SecretKeySpec(secret, "HmacSHA256"));
            return m.doFinal(what);
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException(e);
        }
    }

    private static byte[] join(byte[]... parts) {
        ByteArrayOutputStream all = new ByteArrayOutputStream();
        for (byte[] p : parts) all.write(p, 0, p.length);
        return all.toByteArray();
    }

    @Override
    public synchronized void close() {
        try {
            if (call != null) call.close();
        } catch (IOException ignored) {
            // It is gone either way
        }
        call = null;
    }

    /** Looks through the home network for a PC that knows this secret. Null if there is none. */
    public static String find(byte[] secret) throws InterruptedException {
        Set<String> all = new LinkedHashSet<>();
        try {
            for (NetworkInterface n : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                if (!n.isUp() || n.isLoopback()) continue;
                for (InetAddress a : Collections.list(n.getInetAddresses())) {
                    if (!(a instanceof Inet4Address) || !a.isSiteLocalAddress()) continue;
                    String start = a.getHostAddress().replaceAll("\\d+$", "");
                    for (int i = 1; i < 255; i++) all.add(start + i);
                }
            }
        } catch (SocketException e) {
            return null;
        }
        return find(secret, all);
    }

    static String find(byte[] secret, Collection<String> all) throws InterruptedException {
        ExecutorService many = Executors.newFixedThreadPool(64);
        try {
            CompletionService<String> found = new ExecutorCompletionService<>(many);
            for (String host : all) {
                found.submit(() -> {
                    try (Socket s = new Socket()) {
                        s.connect(new InetSocketAddress(host, PORT), 700);
                    } catch (IOException e) {
                        return null;
                    }
                    // Somebody is there. Only the right PC can answer so that it makes sense.
                    try (Link link = new Link(secret)) {
                        link.ask(host, "state");
                        return host;
                    } catch (IOException e) {
                        return null;
                    }
                });
            }
            for (int i = 0; i < all.size(); i++) {
                try {
                    String host = found.take().get();
                    if (host != null) return host;
                } catch (ExecutionException ignored) {
                    // Not that one
                }
            }
            return null;
        } finally {
            many.shutdownNow();
        }
    }
}
