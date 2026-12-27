package cl.dinokart.game;

import android.content.Context;
import android.net.nsd.NsdManager;
import android.net.nsd.NsdServiceInfo;
import android.net.wifi.WifiManager;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.InterfaceAddress;
import java.net.NetworkInterface;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Para que las salas de la red Wi-Fi aparezcan solas, como en Dino Run: quien creó la sala la
 * anuncia por NSD/mDNS y por un "faro" UDP cada segundo; los demás escuchan las dos cosas.
 * Con que una llegue, basta. Nadie escribe direcciones ni códigos.
 */
final class Faro {
    private static final String TIPO = "_dinokart._tcp";
    private static final int PUERTO = 47778;

    private static final class Vista {
        String ip;
        int jugadores = 1;
        int dino;
        long visto;      // último faro UDP; 0 si solo se vio por NSD
        String servicio; // nombre NSD, para quitarla cuando desaparece
    }

    private final NsdManager nsd;
    private WifiManager.MulticastLock candado;
    private final Map<String, Vista> vistas = new LinkedHashMap<>();

    private Thread anuncio;
    private NsdManager.RegistrationListener registro;
    private String registrada;

    private NsdManager.DiscoveryListener busqueda;
    private DatagramSocket oido;
    private boolean resolviendo;

    Faro(Context c) {
        nsd = (NsdManager) c.getSystemService(Context.NSD_SERVICE);
        WifiManager wifi = (WifiManager) c.getApplicationContext().getSystemService(Context.WIFI_SERVICE);
        if (wifi != null) {
            candado = wifi.createMulticastLock("dinokart-lan");
            candado.setReferenceCounted(false);
        }
    }

    private void candado() {
        if (candado == null) return;
        try {
            if (anuncio != null || oido != null) candado.acquire();
            else if (candado.isHeld()) candado.release();
        } catch (RuntimeException ignored) {
            // sin candado igual funciona en la mayoría de los teléfonos
        }
    }

    /* ---------- quien creó la sala ---------- */
    synchronized void anunciar(SalaServer sala) {
        if (anuncio != null) return;
        anuncio = new Thread(() -> {
            try (DatagramSocket ds = new DatagramSocket()) {
                ds.setBroadcast(true);
                while (!Thread.currentThread().isInterrupted()) {
                    List<JSONObject> abiertas = sala.abiertas();
                    registrar(abiertas.isEmpty() ? null : abiertas.get(0));
                    for (JSONObject s : abiertas) {
                        byte[] b = s.put("dk", 1).toString().getBytes(StandardCharsets.UTF_8);
                        for (InetAddress a : destinos()) {
                            try {
                                ds.send(new DatagramPacket(b, b.length, a, PUERTO));
                            } catch (Exception ignored) {
                                // esa interfaz no admite broadcast
                            }
                        }
                    }
                    Thread.sleep(1000);
                }
            } catch (Exception ignored) {
                // se cerró la app o no hay red
            }
        }, "faro");
        anuncio.setDaemon(true);
        anuncio.start();
        candado();
    }

    /* El nombre del servicio lleva el código y el dino: con eso el invitado ya puede entrar. */
    private synchronized void registrar(JSONObject s) {
        String nombre = s == null ? null : "DinoKart-" + s.optString("c") + "-" + s.optInt("d");
        if (nombre == null ? registrada == null : nombre.equals(registrada)) return;
        if (registro != null) {
            try {
                nsd.unregisterService(registro);
            } catch (RuntimeException ignored) {
                // no alcanzó a registrarse
            }
            registro = null;
        }
        registrada = nombre;
        if (nombre == null) return;
        try {
            NsdServiceInfo si = new NsdServiceInfo();
            si.setServiceName(nombre);
            si.setServiceType(TIPO);
            si.setPort(8080);
            registro = new NsdManager.RegistrationListener() {
                @Override public void onServiceRegistered(NsdServiceInfo i) { }
                @Override public void onRegistrationFailed(NsdServiceInfo i, int c) { }
                @Override public void onServiceUnregistered(NsdServiceInfo i) { }
                @Override public void onUnregistrationFailed(NsdServiceInfo i, int c) { }
            };
            nsd.registerService(si, NsdManager.PROTOCOL_DNS_SD, registro);
        } catch (RuntimeException e) {
            registro = null;
        }
    }

    private static List<InetAddress> destinos() {
        List<InetAddress> l = new ArrayList<>();
        try {
            for (NetworkInterface n : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                if (!n.isUp() || n.isLoopback()) continue;
                for (InterfaceAddress a : n.getInterfaceAddresses()) {
                    InetAddress b = a.getBroadcast();
                    if (b != null && !l.contains(b)) l.add(b);
                }
            }
            l.add(InetAddress.getByName("255.255.255.255"));
        } catch (Exception ignored) {
            // sin red
        }
        return l;
    }

    /* ---------- quien busca sala ---------- */
    synchronized void buscar() {
        if (oido != null) return;
        try {
            oido = new DatagramSocket(null);
            oido.setReuseAddress(true);
            oido.bind(new InetSocketAddress(PUERTO));
        } catch (Exception e) {
            if (oido != null) oido.close();
            oido = null;
            return;
        }
        final DatagramSocket ds = oido;
        Thread t = new Thread(() -> {
            byte[] buf = new byte[512];
            while (!ds.isClosed()) {
                try {
                    DatagramPacket p = new DatagramPacket(buf, buf.length);
                    ds.receive(p);
                    JSONObject o = new JSONObject(new String(p.getData(), 0, p.getLength(), StandardCharsets.UTF_8));
                    if (o.optInt("dk") == 1) {
                        ver(o.optString("c"), p.getAddress(), o.optInt("k", 1), o.optInt("d"), System.currentTimeMillis(), null);
                    }
                } catch (Exception ignored) {
                    // paquete ajeno, o se dejó de buscar
                }
            }
        }, "faro-oido");
        t.setDaemon(true);
        t.start();
        try {
            busqueda = new NsdManager.DiscoveryListener() {
                @Override public void onDiscoveryStarted(String s) { }
                @Override public void onDiscoveryStopped(String s) { }
                @Override public void onStartDiscoveryFailed(String s, int c) { }
                @Override public void onStopDiscoveryFailed(String s, int c) { }
                @Override public void onServiceFound(NsdServiceInfo i) { resolver(i); }
                @Override public void onServiceLost(NsdServiceInfo i) { perder(i.getServiceName()); }
            };
            nsd.discoverServices(TIPO, NsdManager.PROTOCOL_DNS_SD, busqueda);
        } catch (RuntimeException e) {
            busqueda = null;
        }
        candado();
    }

    /* Android resuelve de a un servicio; los que lleguen mientras tanto se vuelven a anunciar solos o llegan por UDP. */
    @SuppressWarnings("deprecation")
    private synchronized void resolver(NsdServiceInfo i) {
        if (resolviendo) return;
        resolviendo = true;
        try {
            nsd.resolveService(i, new NsdManager.ResolveListener() {
                @Override public void onResolveFailed(NsdServiceInfo s, int c) { listo(); }
                @Override public void onServiceResolved(NsdServiceInfo s) {
                    listo();
                    String[] partes = s.getServiceName().split("-");
                    if (partes.length >= 3 && s.getHost() != null) {
                        int dino = partes[2].matches("[0-4]") ? Integer.parseInt(partes[2]) : 0;
                        ver(partes[1], s.getHost(), 0, dino, 0, s.getServiceName());
                    }
                }
            });
        } catch (RuntimeException e) {
            resolviendo = false;
        }
    }

    private synchronized void listo() {
        resolviendo = false;
    }

    private synchronized void ver(String codigo, InetAddress de, int jugadores, int dino, long ahora, String servicio) {
        // solo salas de la red local y con la forma esperada
        if (oido == null || !codigo.matches("[A-Z]{4}") || dino < 0 || dino > 4) return;
        if (de.getAddress().length != 4 || !(de.isSiteLocalAddress() || de.isLinkLocalAddress())) return;
        if (!vistas.containsKey(codigo) && vistas.size() >= 12) return;
        Vista v = vistas.get(codigo);
        if (v == null) {
            v = new Vista();
            vistas.put(codigo, v);
        }
        v.ip = de.getHostAddress();
        v.dino = dino;
        if (jugadores > 0 && jugadores < 5) v.jugadores = jugadores;
        if (ahora > 0) v.visto = ahora;
        if (servicio != null) v.servicio = servicio;
    }

    private synchronized void perder(String servicio) {
        vistas.values().removeIf(v -> servicio.equals(v.servicio));
    }

    /** Salas a la vista, en JSON para el juego. */
    synchronized String salas() {
        JSONArray a = new JSONArray();
        long ahora = System.currentTimeMillis();
        vistas.values().removeIf(v -> v.visto > 0 && ahora - v.visto > 5000);
        try {
            for (Map.Entry<String, Vista> e : vistas.entrySet()) {
                Vista v = e.getValue();
                a.put(new JSONObject().put("c", e.getKey()).put("ip", v.ip).put("k", v.jugadores).put("d", v.dino));
            }
        } catch (Exception ignored) {
            // no puede fallar con estos tipos
        }
        return a.toString();
    }

    synchronized void dejarDeBuscar() {
        if (busqueda != null) {
            try {
                nsd.stopServiceDiscovery(busqueda);
            } catch (RuntimeException ignored) {
                // no alcanzó a partir
            }
            busqueda = null;
        }
        if (oido != null) oido.close();
        oido = null;
        resolviendo = false;
        vistas.clear();
        candado();
    }

    synchronized void cerrar() {
        dejarDeBuscar();
        if (anuncio != null) anuncio.interrupt();
        anuncio = null;
        registrar(null);
        candado();
    }
}
