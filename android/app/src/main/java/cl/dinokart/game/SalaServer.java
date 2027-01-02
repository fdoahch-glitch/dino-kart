package cl.dinokart.game;

import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetAddress;
import java.net.NetworkInterface;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Base64;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.BlockingQueue;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * La sala de la red Wi-Fi cuando la abre un celular: el mismo protocolo (Socket.IO sobre
 * WebSocket) y las mismas reglas que server/server.js. Solo reparte mensajes, validando
 * forma, tamaño y dueño de cada kart, y solo atiende aparatos de la red local.
 */
public final class SalaServer {
    private static final int MAX_CLIENTES = 8;
    private static final int MAX_MENSAJE = 8192;
    private static final String LETRAS = "ABCDEFGHJKMNPQRSTUVWXYZ";

    private final ServerSocket puerto;
    private final SecureRandom azar = new SecureRandom();
    private final List<Cliente> clientes = new ArrayList<>();
    private final Map<String, Sala> salas = new LinkedHashMap<>();

    private static final class Jugador {
        int d;
        boolean listo;
        boolean r; // marcó "Listo" en la sala
    }

    private static final class Sala {
        String code;
        Cliente host;
        boolean corriendo;
        boolean esperando;
        final Map<Cliente, Jugador> j = new LinkedHashMap<>();
    }

    public SalaServer(int numero) throws IOException {
        puerto = new ServerSocket(numero);
        hilo(this::aceptar);
        hilo(this::latir);
    }

    public void cerrar() {
        try {
            puerto.close();
        } catch (IOException ignored) {
            // ya estaba cerrado
        }
        synchronized (this) {
            for (Cliente c : new ArrayList<>(clientes)) c.cortar();
        }
    }

    /** Direcciones IPv4 de este aparato en la red local, para dictarlas a los demás. */
    public static List<String> direcciones() {
        List<String> ips = new ArrayList<>();
        try {
            for (NetworkInterface n : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                if (!n.isUp() || n.isLoopback()) continue;
                for (InetAddress a : Collections.list(n.getInetAddresses())) {
                    if (a.getAddress().length == 4 && a.isSiteLocalAddress()) ips.add(a.getHostAddress());
                }
            }
        } catch (IOException ignored) {
            // sin red: lista vacía
        }
        return ips;
    }

    private static void hilo(Runnable r) {
        Thread t = new Thread(r, "sala");
        t.setDaemon(true);
        t.start();
    }

    private void aceptar() {
        while (!puerto.isClosed()) {
            try {
                Socket s = puerto.accept();
                InetAddress de = s.getInetAddress();
                boolean local = de.isLoopbackAddress() || de.isSiteLocalAddress() || de.isLinkLocalAddress();
                synchronized (this) {
                    if (!local || clientes.size() >= MAX_CLIENTES) {
                        s.close();
                        continue;
                    }
                    Cliente c = new Cliente(s);
                    clientes.add(c);
                    hilo(c::leer);
                    hilo(c::escribir);
                }
            } catch (IOException e) {
                if (puerto.isClosed()) return;
            }
        }
    }

    /** Salas a las que todavía se puede entrar, para anunciarlas en la red. */
    synchronized List<JSONObject> abiertas() throws Exception {
        List<JSONObject> a = new ArrayList<>();
        for (Sala s : salas.values()) {
            if (s.corriendo || s.j.size() >= 5) continue;
            a.add(new JSONObject().put("c", s.code).put("k", s.j.size()).put("d", s.j.get(s.host).d));
        }
        return a;
    }

    /* Engine.IO: el servidor manda el latido; sin él el navegador corta a los 45 s. */
    private void latir() {
        while (!puerto.isClosed()) {
            try {
                Thread.sleep(20000);
            } catch (InterruptedException e) {
                return;
            }
            synchronized (this) {
                for (Cliente c : clientes) c.enviar("2");
            }
        }
    }

    private final class Cliente {
        private final Socket s;
        private final String id;
        private final BlockingQueue<byte[]> salida = new ArrayBlockingQueue<>(256);
        private volatile boolean cerrado;
        private Sala sala;
        private double fichas = 120;
        private long antes = System.currentTimeMillis();

        Cliente(Socket s) {
            this.s = s;
            byte[] b = new byte[12];
            azar.nextBytes(b);
            id = Base64.getUrlEncoder().withoutPadding().encodeToString(b);
        }

        void cortar() {
            cerrado = true;
            try {
                s.close();
            } catch (IOException ignored) {
                // ya estaba cerrado
            }
            salida.offer(new byte[0]);
        }

        void enviar(String texto) {
            byte[] p = texto.getBytes(StandardCharsets.UTF_8);
            if (p.length > 65535) return;
            int cab = p.length < 126 ? 2 : 4;
            byte[] m = new byte[cab + p.length];
            m[0] = (byte) 0x81;
            if (cab == 2) {
                m[1] = (byte) p.length;
            } else {
                m[1] = 126;
                m[2] = (byte) (p.length >> 8);
                m[3] = (byte) p.length;
            }
            System.arraycopy(p, 0, m, cab, p.length);
            // un aparato que no lee no puede frenar a los demás
            if (!salida.offer(m)) cortar();
        }

        void escribir() {
            try {
                while (true) {
                    byte[] m = salida.take();
                    if (cerrado) return;
                    OutputStream o = s.getOutputStream();
                    o.write(m);
                    o.flush();
                }
            } catch (IOException | InterruptedException e) {
                cortar();
            }
        }

        void leer() {
            try {
                s.setSoTimeout(60000);
                s.setTcpNoDelay(true);
                DataInputStream in = new DataInputStream(new BufferedInputStream(s.getInputStream()));
                saludo(in);
                enviar("0{\"sid\":\"" + id + "\",\"upgrades\":[],\"pingInterval\":20000,\"pingTimeout\":25000,\"maxPayload\":" + MAX_MENSAJE + "}");
                while (!cerrado) {
                    int a = in.readUnsignedByte(), b = in.readUnsignedByte();
                    int op = a & 0x0f;
                    long n = b & 0x7f;
                    if (n == 126) n = in.readUnsignedShort();
                    else if (n == 127) n = in.readLong();
                    // los clientes siempre enmascaran y no fragmentan mensajes tan cortos
                    if ((a & 0x80) == 0 || (b & 0x80) == 0 || n < 0 || n > MAX_MENSAJE) break;
                    byte[] clave = new byte[4];
                    in.readFully(clave);
                    byte[] datos = new byte[(int) n];
                    in.readFully(datos);
                    for (int i = 0; i < datos.length; i++) datos[i] ^= clave[i & 3];
                    if (op == 8) break;
                    if (op == 1) recibir(this, new String(datos, StandardCharsets.UTF_8));
                }
            } catch (Exception e) {
                // conexión cortada o mensaje malformado
            } finally {
                cortar();
                irse(this);
            }
        }

        /* Saludo HTTP que convierte la conexión en WebSocket. */
        private void saludo(InputStream in) throws Exception {
            StringBuilder cab = new StringBuilder();
            while (cab.indexOf("\r\n\r\n") < 0) {
                int c = in.read();
                if (c < 0 || cab.length() > 4096) throw new IOException("saludo");
                cab.append((char) c);
            }
            String clave = null;
            for (String linea : cab.toString().split("\r\n")) {
                if (linea.regionMatches(true, 0, "Sec-WebSocket-Key:", 0, 18)) clave = linea.substring(18).trim();
            }
            if (clave == null) throw new IOException("no es websocket");
            byte[] h = MessageDigest.getInstance("SHA-1")
                    .digest((clave + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").getBytes(StandardCharsets.US_ASCII));
            OutputStream o = s.getOutputStream();
            o.write(("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: "
                    + Base64.getEncoder().encodeToString(h) + "\r\n\r\n").getBytes(StandardCharsets.US_ASCII));
            o.flush();
        }
    }

    private synchronized void recibir(Cliente c, String m) throws Exception {
        if (m.startsWith("40")) {
            c.enviar("40{\"sid\":\"" + c.id + "\"}");
            return;
        }
        if (m.startsWith("41")) {
            c.cortar();
            return;
        }
        if (!m.startsWith("42")) return;
        long ahora = System.currentTimeMillis();
        c.fichas = Math.min(120, c.fichas + (ahora - c.antes) * 0.06);
        c.antes = ahora;
        if (c.fichas < 1) return;
        c.fichas -= 1;
        int i = 2;
        while (i < m.length() && Character.isDigit(m.charAt(i))) i++;
        String ack = m.substring(2, i);
        JSONArray a = new JSONArray(m.substring(i));
        JSONObject d = a.optJSONObject(1);
        if (d == null) return;
        switch (a.getString(0)) {
            case "sala-crear": crear(c, d, ack); break;
            case "sala-unir": unir(c, d, ack); break;
            case "sala-empezar": empezar(c, d); break;
            case "sala-preparado":
                if (c.sala != null && !c.sala.corriendo) {
                    c.sala.j.get(c).r = d.optBoolean("v");
                    avisar(c.sala);
                }
                break;
            case "sala-listo":
                if (c.sala != null) {
                    c.sala.j.get(c).listo = true;
                    revisarListos(c.sala);
                }
                break;
            case "sala-volver":
                if (c.sala != null) {
                    c.sala.corriendo = false;
                    avisar(c.sala);
                }
                break;
            case "sala-datos": datos(c, d); break;
            default: break;
        }
    }

    /* Entero de JSON dentro de un rango; -1 si no lo es. */
    private static int entero(Object v, int min, int max) {
        if (!(v instanceof Number)) return -1;
        double x = ((Number) v).doubleValue();
        return x == Math.floor(x) && x >= min && x <= max ? (int) x : -1;
    }

    private void responder(Cliente c, String ack, JSONObject r) {
        if (!ack.isEmpty()) c.enviar("43" + ack + new JSONArray().put(r));
    }

    private void fallo(Cliente c, String ack, String error) throws Exception {
        responder(c, ack, new JSONObject().put("ok", false).put("error", error));
    }

    private void emitir(Sala s, Cliente menos, String evento, JSONObject datos) {
        String m = "42" + new JSONArray().put(evento).put(datos);
        for (Cliente q : s.j.keySet()) if (q != menos) q.enviar(m);
    }

    private JSONArray jugadores(Sala s) throws Exception {
        JSONArray a = new JSONArray();
        for (Map.Entry<Cliente, Jugador> e : s.j.entrySet()) {
            a.put(new JSONObject().put("id", e.getKey().id).put("d", e.getValue().d).put("r", e.getValue().r));
        }
        return a;
    }

    private void avisar(Sala s) throws Exception {
        emitir(s, null, "sala", new JSONObject().put("code", s.code).put("host", s.host.id).put("j", jugadores(s)));
    }

    private void revisarListos(Sala s) {
        if (!s.esperando) return;
        for (Jugador q : s.j.values()) if (!q.listo) return;
        s.esperando = false;
        emitir(s, null, "sala-ya", new JSONObject());
    }

    private void entrar(Cliente c, Sala s, int dino, String ack) throws Exception {
        Jugador q = new Jugador();
        q.d = dino;
        s.j.put(c, q);
        c.sala = s;
        responder(c, ack, new JSONObject().put("ok", true).put("code", s.code).put("d", dino));
        avisar(s);
    }

    private void crear(Cliente c, JSONObject d, String ack) throws Exception {
        int dino = entero(d.opt("d"), 0, 4);
        if (dino < 0) return;
        if (c.sala != null) {
            fallo(c, ack, "Ya estás en una sala");
            return;
        }
        Sala s = new Sala();
        do {
            StringBuilder b = new StringBuilder();
            for (int i = 0; i < 4; i++) b.append(LETRAS.charAt(azar.nextInt(LETRAS.length())));
            s.code = b.toString();
        } while (salas.containsKey(s.code));
        s.host = c;
        salas.put(s.code, s);
        entrar(c, s, dino, ack);
    }

    private void unir(Cliente c, JSONObject d, String ack) throws Exception {
        int dino = entero(d.opt("d"), 0, 4);
        if (dino < 0) return;
        if (c.sala != null) {
            fallo(c, ack, "Ya estás en una sala");
            return;
        }
        Sala s = salas.get(d.optString("code"));
        if (s == null) {
            fallo(c, ack, "No existe una sala con ese código");
            return;
        }
        if (s.corriendo) {
            fallo(c, ack, "Esa carrera ya empezó");
            return;
        }
        boolean[] usados = new boolean[5];
        for (Jugador q : s.j.values()) usados[q.d] = true;
        for (int i = 0; usados[dino] && i < 5; i++) if (!usados[i]) dino = i;
        if (usados[dino]) {
            fallo(c, ack, "La sala está llena");
            return;
        }
        entrar(c, s, dino, ack);
    }

    private void empezar(Cliente c, JSONObject d) throws Exception {
        Sala s = c.sala;
        int lvl = entero(d.opt("lvl"), 0, 4), df = entero(d.opt("df"), 0, 2);
        if (s == null || s.host != c || s.corriendo || lvl < 0 || df < 0) return;
        s.corriendo = true;
        s.esperando = true;
        for (Jugador q : s.j.values()) q.listo = q.r = false;
        emitir(s, null, "sala-inicio", new JSONObject().put("lvl", lvl).put("df", df).put("j", jugadores(s)));
    }

    /* Cada uno mueve su dino; quien creó la sala mueve además a los rivales sin jugador. */
    private boolean mio(Cliente c, int d) {
        if (d < 0) return false;
        for (Map.Entry<Cliente, Jugador> e : c.sala.j.entrySet()) if (e.getValue().d == d) return e.getKey() == c;
        return c.sala.host == c;
    }

    private void datos(Cliente c, JSONObject d) throws Exception {
        Sala s = c.sala;
        JSONArray k = d.optJSONArray("k"), e = d.optJSONArray("e");
        if (s == null || !s.corriendo || k == null || e == null || k.length() > 5 || e.length() > 6) return;
        JSONArray karts = new JSONArray(), eventos = new JSONArray();
        for (int i = 0; i < k.length(); i++) {
            JSONArray a = k.optJSONArray(i);
            if (a == null || a.length() != 19) continue;
            boolean bien = true;
            for (int n = 0; n < 19 && bien; n++) {
                Object v = a.get(n);
                bien = v instanceof Number && Math.abs(((Number) v).doubleValue()) <= 1e6;
            }
            if (bien && mio(c, entero(a.get(0), 0, 4))) karts.put(a);
        }
        for (int i = 0; i < e.length(); i++) {
            JSONObject q = e.optJSONObject(i);
            if (q == null) continue;
            int dino = entero(q.opt("d"), 0, 4), it = entero(q.opt("it"), 0, 100);
            if (mio(c, dino) && (it >= 0 && it <= 20 || it == 100)) eventos.put(new JSONObject().put("d", dino).put("it", it));
        }
        emitir(s, c, "sala-datos", new JSONObject().put("k", karts).put("e", eventos));
    }

    private synchronized void irse(Cliente c) {
        clientes.remove(c);
        Sala s = c.sala;
        if (s == null) return;
        c.sala = null;
        s.j.remove(c);
        if (s.j.isEmpty()) {
            salas.remove(s.code);
            return;
        }
        if (s.host == c) s.host = s.j.keySet().iterator().next();
        try {
            avisar(s);
            revisarListos(s);
        } catch (Exception ignored) {
            // no queda nada que avisar
        }
    }
}
