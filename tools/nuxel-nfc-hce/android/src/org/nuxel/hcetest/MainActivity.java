package org.nuxel.hcetest;

import android.app.Activity;
import android.content.Context;
import android.nfc.NfcAdapter;
import android.nfc.cardemulation.CardEmulation;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.widget.TextView;
import java.io.File;

/** Minimal status surface for the non-payment HCE test service. */
public final class MainActivity extends Activity {
    private final Handler handler = new Handler(Looper.getMainLooper());
    private TextView status;
    private NfcAdapter nfc;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);
        status = findViewById(R.id.status);
        nfc = NfcAdapter.getDefaultAdapter(this);
        handler.post(refresh);
    }

    private final Runnable refresh = new Runnable() {
        @Override
        public void run() {
            StringBuilder out = new StringBuilder();
            out.append("Nuxel HCE test\n");
            out.append("AID: ").append(TestHceService.TEST_AID).append("\n");
            out.append("Category: other (non-payment)\n");
            out.append("NFC: ").append(nfc != null && nfc.isEnabled() ? "ON" : "OFF").append("\n");
            if (nfc != null) {
                CardEmulation ce = CardEmulation.getInstance(nfc);
                boolean linked = ce != null && ce.getAidsForService(
                        new android.content.ComponentName(getApplicationContext(),
                                TestHceService.class), CardEmulation.CATEGORY_OTHER) != null;
                out.append("HCE registration: ").append(linked ? "ready" : "not linked").append("\n");
            }
            File receipt = new File(getFilesDir(), "status.txt");
            if (receipt.isFile()) {
                try {
                    out.append("Last APDU: ").append(readText(receipt));
                } catch (Exception ignored) {
                    out.append("Last APDU: (read error)");
                }
            } else {
                out.append("Last APDU: waiting for Nuxel\n");
            out.append("HELLO NUXEL");
            }
            status.setText(out.toString());
            handler.postDelayed(this, 500);
        }
    };

    private static String readText(File file) throws Exception {
        byte[] buf = new byte[(int) Math.min(file.length(), 256)];
        int n;
        try (java.io.FileInputStream in = new java.io.FileInputStream(file)) {
            n = in.read(buf);
        }
        return new String(buf, 0, Math.max(0, n), "UTF-8");
    }

    @Override
    protected void onDestroy() {
        handler.removeCallbacks(refresh);
        super.onDestroy();
    }
}
