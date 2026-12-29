package org.nuxel.hcetest;

import android.content.Context;
import android.nfc.cardemulation.HostApduService;
import android.os.Bundle;
import android.util.Log;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.util.Arrays;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/**
 * Benign dedicated-AID Host Card Emulation endpoint for the Nuxel NFC test.
 * It is not a payment service and never reads account or user data.
 *
 * The SELECT AID and HMAC-SHA256 challenge/response bytes are intentionally
 * simple and deterministic so the Linux reader can verify a genuine round
 * trip without trusting an HCE UID (which Android randomizes).
 */
public final class TestHceService extends HostApduService {
    private static final String TAG = "NuxelHceTest";
    public static final String TEST_AID = "F04E5558454C0001";
    private static final byte[] TEST_KEY =
            "NUXEL-NFC-HCE-TEST-V1".getBytes(StandardCharsets.US_ASCII);
    private static final byte[] SELECT_AID = new byte[] {
            (byte) 0x00, (byte) 0xA4, (byte) 0x04, (byte) 0x00,
            (byte) 0x08, (byte) 0xF0, (byte) 0x4E, (byte) 0x55,
            (byte) 0x58, (byte) 0x45, (byte) 0x4C, (byte) 0x00,
            (byte) 0x01, (byte) 0x00
    };
    private static final byte[] SW_OK = new byte[] {(byte) 0x90, 0x00};
    private static final byte[] SW_UNKNOWN = new byte[] {(byte) 0x6D, 0x00};

    @Override
    public byte[] processCommandApdu(byte[] apdu, Bundle extras) {
        if (apdu == null || apdu.length < 4) {
            postStatus("malformed APDU");
            return SW_UNKNOWN;
        }
        if (Arrays.equals(apdu, SELECT_AID)) {
            if (getSharedPreferences("hce_test", Context.MODE_PRIVATE)
                    .getBoolean("disabled", false)) {
                postStatus("HCE disabled by test switch");
                return SW_UNKNOWN;
            }
            postStatus("AID selected - ready for challenge");
            return SW_OK;
        }
        // CLA INS P1 P2 Lc=16 nonce Le=00 (a normal ISO 7816 short APDU).
        if ((apdu[0] & 0xFF) == 0x80 && (apdu[1] & 0xFF) == 0x10 &&
                apdu[2] == 0 && apdu[3] == 0 && (apdu[4] & 0xFF) == 0x10 &&
                apdu.length == 22) {
            if (getSharedPreferences("hce_test", Context.MODE_PRIVATE)
                    .getBoolean("disabled", false)) {
                postStatus("HCE disabled by test switch");
                return SW_UNKNOWN;
            }
            byte[] nonce = Arrays.copyOfRange(apdu, 5, 21);
            try {
                Mac mac = Mac.getInstance("HmacSHA256");
                mac.init(new SecretKeySpec(TEST_KEY, "HmacSHA256"));
                byte[] digest = mac.doFinal(nonce);
                byte[] response = new byte[18];
                System.arraycopy(digest, 0, response, 0, 16);
                response[16] = (byte) 0x90;
                response[17] = 0x00;
                postStatus("challenge #" + ++challengeCount +
                        " -> " + hex(Arrays.copyOfRange(digest, 0, 4)) + "...");
                return response;
            } catch (GeneralSecurityException exc) {
                Log.e(TAG, "HMAC failed", exc);
                return new byte[] {(byte) 0x6F, 0x00};
            }
        }
        postStatus("unknown APDU");
        return SW_UNKNOWN;
    }

    @Override
    public void onDeactivated(int reason) {
        postStatus(reason == DEACTIVATION_LINK_LOSS ? "link lost" : "deselected");
    }

    private int challengeCount;

    private static String hex(byte[] bytes) {
        StringBuilder out = new StringBuilder();
        for (byte b : bytes) out.append(String.format("%02X", b & 0xFF));
        return out.toString();
    }

    private void postStatus(String text) {
        Log.i(TAG, text);
        try {
            // A tiny file makes the on-device UI status inspectable without any
            // network or IPC dependency.  It contains only benign test status.
            try (java.io.FileOutputStream fos =
                    openFileOutput("status.txt", Context.MODE_PRIVATE)) {
                fos.write(text.getBytes(StandardCharsets.UTF_8));
            } catch (Exception ignored) {
                // No test result depends on logging being available.
            }
        } catch (Exception ignored) {
            // No test result depends on logging being available.
        }
    }
}
