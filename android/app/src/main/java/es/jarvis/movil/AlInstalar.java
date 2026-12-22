package es.jarvis.movil;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInstaller;
import android.util.Log;

/** Lo que dice Android de la actualización: que confirmes tú, que ya está o que ha fallado. */
public class AlInstalar extends BroadcastReceiver {
    static final String VERSION = "version", A_MANO = "a_mano";

    @Override
    @SuppressWarnings("deprecation")
    public void onReceive(Context c, Intent i) {
        int estado = i.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE);
        boolean aMano = i.getBooleanExtra(A_MANO, false);
        Log.i("Jarvis", "actualizar: " + estado + (aMano ? " a mano " : " sola ") + i.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE));
        if (estado == PackageInstaller.STATUS_SUCCESS) return;
        Datos datos = new Datos(c);
        if (estado == PackageInstaller.STATUS_PENDING_USER_ACTION && aMano) {
            Intent confirmar = i.getParcelableExtra(Intent.EXTRA_INTENT);
            if (confirmar != null) c.startActivity(confirmar.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            return;
        }
        if (!aMano) {  // sola no puede: que quede el aviso de arriba y no lo intente cada vez
            Actualizar.apuntarFallo(datos, i.getStringExtra(VERSION));
            if (estado == PackageInstaller.STATUS_PENDING_USER_ACTION) {
                try {
                    c.getPackageManager().getPackageInstaller()
                            .abandonSession(i.getIntExtra(PackageInstaller.EXTRA_SESSION_ID, -1));
                } catch (Exception ignorado) {
                    // ya no está
                }
            }
        } else if (estado != PackageInstaller.STATUS_FAILURE_ABORTED) {  // abortada: le has dado tú a cancelar
            Actualizar.enNavegador(c);
        }
    }
}
