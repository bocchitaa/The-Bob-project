package bob.phone;

import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import java.io.IOException;
import java.security.*;
import java.util.Arrays;
import javax.crypto.*;
import javax.crypto.spec.GCMParameterSpec;

/** Keeps the secret encrypted with a key that never leaves the phone's own key store, so a copy of the app's files is useless. */
final class Vault {
    private static final String NAME = "bob";

    private static Key key(boolean make) throws GeneralSecurityException, IOException {
        KeyStore store = KeyStore.getInstance("AndroidKeyStore");
        store.load(null);
        Key k = store.getKey(NAME, null);
        if (k != null || !make) return k;
        KeyGenerator g = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore");
        g.init(new KeyGenParameterSpec.Builder(NAME, KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).setKeySize(256).build());
        return g.generateKey();
    }

    static String lock(byte[] secret) throws GeneralSecurityException, IOException {
        Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
        c.init(Cipher.ENCRYPT_MODE, key(true));
        byte[] once = c.getIV(), sealed = c.doFinal(secret), all = Arrays.copyOf(once, once.length + sealed.length);
        System.arraycopy(sealed, 0, all, once.length, sealed.length);
        return Base64.encodeToString(all, Base64.NO_WRAP);
    }

    static byte[] open(String locked) throws GeneralSecurityException, IOException {
        byte[] all = Base64.decode(locked, Base64.NO_WRAP);
        Key k = key(false);
        if (k == null) throw new KeyStoreException("no key");
        Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
        c.init(Cipher.DECRYPT_MODE, k, new GCMParameterSpec(128, all, 0, 12));
        return c.doFinal(all, 12, all.length - 12);
    }
}
